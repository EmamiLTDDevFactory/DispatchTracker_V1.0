import os
import threading
import time
import requests
from dotenv import load_dotenv
from typing import Any, Optional

load_dotenv()

SAP_TIMEOUT = int(os.getenv("SAP_TIMEOUT", 30))

ENTITY = {
    "otp":         "OtpGenSet",
    "login":       "LoginSet",
    "invoice":     "InvoiceSet",
    "invoice_pend": "InvoicePendSet",
    "invoice_disp": "InvoiceDispSet",
    "invoice_comp": "InvoiceCompSet",
    "invoice_ret":  "InvoiceRetSet",
    "invoice_canc": "InvoiceCanSet",
    "depot":       "DepotSet",
    "transport":   "TransportSet",
    "credit":      "CreditSet",
}


class SAPODataError(Exception):
    def __init__(self, message: str, status_code: int = 0):
        super().__init__(message)
        self.status_code = status_code


def build_key(**kwargs: Any) -> str:
    parts = []
    for k, v in kwargs.items():
        parts.append(f"{k}='{v}'" if isinstance(v, str) else f"{k}={v}")
    return ",".join(parts)


class SAPODataClient:

    def __init__(self, base_url: str, username: str = "", password: str = "",
                 token_url: str = "", client_id: str = "", client_secret: str = "",
                 scope: str = "", csrf_enabled: bool = True):
        self.base_url = base_url.rstrip("/")
        self._session = requests.Session()
        if username:
            self._session.auth = (username, password)
        self._token_url = token_url
        self._client_id = client_id
        self._client_secret = client_secret
        self._scope = scope
        self._csrf_enabled = csrf_enabled
        self._access_token = ""
        self._token_expires_at = 0.0
        self._token_lock = threading.Lock()
        self._csrf_token: str = ""

    @property
    def uses_oauth(self) -> bool:
        return bool(self._token_url)

    def _get_access_token(self) -> str:
        """Return a cached Entra access token, refreshing it before expiry."""
        if not self.uses_oauth:
            return ""
        if self._access_token and time.monotonic() < self._token_expires_at - 60:
            return self._access_token

        with self._token_lock:
            if self._access_token and time.monotonic() < self._token_expires_at - 60:
                return self._access_token
            try:
                response = requests.post(
                    self._token_url,
                    data={
                        "grant_type": "client_credentials",
                        "client_id": self._client_id,
                        "client_secret": self._client_secret,
                        "scope": self._scope,
                    },
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    timeout=SAP_TIMEOUT,
                )
            except requests.exceptions.RequestException as exc:
                raise SAPODataError(f"Unable to obtain Azure access token: {exc}")

            if not response.ok:
                try:
                    azure_error = str(response.json().get("error", "unknown_error"))
                except (ValueError, AttributeError):
                    azure_error = "unknown_error"
                raise SAPODataError(
                    f"Azure token request failed ({azure_error}, HTTP {response.status_code}). "
                    "Check Azure app permissions and token settings.",
                    response.status_code,
                )
            try:
                token_data = response.json()
                token = token_data["access_token"]
                expires_in = int(token_data.get("expires_in", 3600))
            except (ValueError, KeyError, TypeError):
                raise SAPODataError("Azure token endpoint returned an invalid token response.")

            self._access_token = token
            self._token_expires_at = time.monotonic() + max(expires_in, 60)
            return token

    def _fetch_csrf_token(self) -> str:
        r = self._session.get(
            # The API gateway rejects a CSRF fetch against $metadata. SAP OData
            # returns the same token from the service root and keeps its session
            # cookie on this Session for the subsequent write request.
            f"{self.base_url}/",
            headers={**self._headers(), "X-CSRF-Token": "Fetch"},
            timeout=SAP_TIMEOUT,
        )
        token = r.headers.get("X-CSRF-Token", "")
        if not token:
            raise SAPODataError(
                f"SAP did not return a CSRF token (HTTP {r.status_code}). "
                "Check credentials or VPN connection."
            )
        return token

    def _headers(self, csrf: bool = False) -> dict:
        h = {"Accept": "application/json", "Content-Type": "application/json"}
        access_token = self._get_access_token()
        if access_token:
            h["Authorization"] = f"Bearer {access_token}"
        if csrf:
            if not self._csrf_token:
                self._csrf_token = self._fetch_csrf_token()
            h["X-CSRF-Token"] = self._csrf_token
        return h

    def _parse(self, r: requests.Response) -> Any:
        if not r.content or r.status_code == 204:
            if r.ok:
                return {}
            raise SAPODataError(f"SAP error (HTTP {r.status_code})", r.status_code)
        try:
            body = r.json()
        except Exception:
            if r.ok:
                return {}
            raise SAPODataError(
                f"Invalid response (HTTP {r.status_code}): {r.text[:300]}",
                r.status_code,
            )
        if not r.ok:
            msg = body.get("error", {}).get("message", {}).get("value") or r.text[:300]
            raise SAPODataError(msg, r.status_code)
        return body.get("d", body)

    def _request(self, method: str, url: str, csrf: Optional[bool] = None, **kwargs) -> Any:
        if csrf is None:
            csrf = self._csrf_enabled and method.upper() in ("POST", "PATCH", "PUT", "DELETE")
        try:
            r = self._session.request(method, url, headers=self._headers(csrf=csrf), **kwargs)
            if r.status_code == 403 and csrf:
                self._csrf_token = self._fetch_csrf_token()
                r = self._session.request(method, url, headers=self._headers(csrf=csrf), **kwargs)
        except requests.exceptions.ConnectionError:
            raise SAPODataError("Cannot reach SAP server. Please check your network or VPN connection.")
        except requests.exceptions.Timeout:
            raise SAPODataError("SAP server request timed out. Please try again.")
        except requests.exceptions.RequestException as e:
            raise SAPODataError(f"SAP request failed: {e}")
        return self._parse(r)

    def get(self, entity_set: str, key: str = "", params: dict = None) -> Any:
        url = f"{self.base_url}/{entity_set}"
        if key:
            url += f"({key})"
        return self._request("GET", url, params=params or {}, timeout=SAP_TIMEOUT)

    def post(self, entity_set: str, payload: dict, csrf: Optional[bool] = None) -> Any:
        return self._request("POST", f"{self.base_url}/{entity_set}",
                             json=payload, timeout=SAP_TIMEOUT, csrf=csrf)

    def patch(self, entity_set: str, key: str, payload: dict) -> Any:
        return self._request("PATCH", f"{self.base_url}/{entity_set}({key})",
                             json=payload, timeout=SAP_TIMEOUT)

    def delete(self, entity_set: str, key: str) -> Any:
        return self._request("DELETE", f"{self.base_url}/{entity_set}({key})",
                             timeout=SAP_TIMEOUT)


_client: Optional[SAPODataClient] = None
_client_lock = threading.Lock()
def get_client() -> SAPODataClient:
    global _client
    if _client is None:
        with _client_lock:
            if _client is None:
                base_url = (os.environ.get("SAP_BASE_URL") or os.environ.get("SAP_ODATA_URL", "")).strip()
                token_url = os.environ.get("AZURE_OAUTH_TOKEN_URL", "").strip()
                client_id = os.environ.get("AZURE_CLIENT_ID", "").strip()
                client_secret = os.environ.get("AZURE_CLIENT_SECRET", "").strip()
                scope = os.environ.get("AZURE_SCOPE", "").strip()
                csrf_enabled = os.environ.get("SAP_CSRF_ENABLED", "true").strip().lower() in ("1", "true", "yes")
                if token_url and not all((client_id, client_secret, scope)):
                    raise SAPODataError("Azure OAuth is incomplete. Set AZURE_CLIENT_ID, AZURE_CLIENT_SECRET, and AZURE_SCOPE.")
                if not base_url:
                    raise SAPODataError("SAP_BASE_URL (or SAP_ODATA_URL) is not configured.")
                _client = SAPODataClient(
                    base_url=base_url,
                    username=os.environ.get("SAP_USERNAME", ""),
                    password=os.environ.get("SAP_PASSWORD", ""),
                    token_url=token_url,
                    client_id=client_id,
                    client_secret=client_secret,
                    scope=scope,
                    csrf_enabled=csrf_enabled,
                )
    return _client

