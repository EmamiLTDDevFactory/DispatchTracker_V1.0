import os
import threading
import requests
from typing import Any, Optional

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

    def __init__(self, base_url: str, username: str = "", password: str = ""):
        self.base_url = base_url.rstrip("/")
        self._session = requests.Session()
        if username:
            self._session.auth = (username, password)
        self._csrf_token: str = ""

    def _fetch_csrf_token(self) -> str:
        r = self._session.get(
            f"{self.base_url}/$metadata",
            headers={"X-CSRF-Token": "Fetch"},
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

    def _request(self, method: str, url: str, **kwargs) -> Any:
        csrf = method.upper() in ("POST", "PATCH", "PUT", "DELETE")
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

    def post(self, entity_set: str, payload: dict) -> Any:
        return self._request("POST", f"{self.base_url}/{entity_set}",
                             json=payload, timeout=SAP_TIMEOUT)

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
                base_url = os.environ.get("SAP_ODATA_URL", "").strip()
                if not base_url:
                    base_url = "http://emamidev.emami.local:8080/sap/opu/odata/sap/ZIT_DISP_INTL_ANALYTICS_SRV"
                _client = SAPODataClient(
                    base_url=base_url,
                    username=os.environ.get("SAP_USERNAME", "IT_FCOMMON"),
                    password=os.environ.get("SAP_PASSWORD", "Emami@1234"),
                )
    return _client

