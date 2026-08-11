import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sap.client import SAPODataClient, SAPODataError


class OAuthClientTests(unittest.TestCase):
    def build_client(self):
        return SAPODataClient(
            base_url="https://sap.example.test/service",
            token_url="https://login.example.test/token",
            client_id="client-id",
            client_secret="secret",
            scope="api://sap-api/.default",
        )

    @patch("sap.client.requests.post")
    def test_oauth_token_is_requested_and_used_as_bearer_auth(self, mock_post):
        token_response = Mock(ok=True)
        token_response.json.return_value = {"access_token": "test-token", "expires_in": 3600}
        mock_post.return_value = token_response
        client = self.build_client()

        headers = client._headers()

        self.assertEqual(headers["Authorization"], "Bearer test-token")
        self.assertEqual(mock_post.call_count, 1)
        self.assertEqual(mock_post.call_args.kwargs["data"]["grant_type"], "client_credentials")
        self.assertEqual(mock_post.call_args.kwargs["data"]["scope"], "api://sap-api/.default")

        self.assertEqual(client._headers()["Authorization"], "Bearer test-token")
        self.assertEqual(mock_post.call_count, 1)

    @patch("sap.client.requests.post")
    def test_token_failure_does_not_expose_response_body(self, mock_post):
        token_response = Mock(ok=False, status_code=401)
        token_response.text = "sensitive diagnostic"
        token_response.json.return_value = {"error": "invalid_client"}
        mock_post.return_value = token_response

        with self.assertRaises(SAPODataError) as error:
            self.build_client()._headers()

        self.assertIn("HTTP 401", str(error.exception))
        self.assertIn("invalid_client", str(error.exception))
        self.assertNotIn("sensitive diagnostic", str(error.exception))

    @patch("sap.client.requests.post")
    def test_csrf_fetch_uses_service_root_and_bearer_auth(self, mock_post):
        token_response = Mock(ok=True)
        token_response.json.return_value = {"access_token": "test-token", "expires_in": 3600}
        mock_post.return_value = token_response
        client = self.build_client()
        response = Mock(headers={"X-CSRF-Token": "csrf-token"})
        client._session.get = Mock(return_value=response)

        self.assertEqual(client._fetch_csrf_token(), "csrf-token")
        self.assertEqual(client._session.get.call_args.args[0], "https://sap.example.test/service/")
        self.assertEqual(client._session.get.call_args.kwargs["headers"]["Authorization"], "Bearer test-token")

    def test_post_can_skip_csrf_for_bearer_authenticated_login(self):
        client = SAPODataClient(base_url="https://sap.example.test/service")
        client._request = Mock(return_value={})

        client.post("LoginSet", {"Email": "user@example.test"}, csrf=False)

        self.assertFalse(client._request.call_args.kwargs["csrf"])

    def test_csrf_can_be_disabled_for_an_oauth_gateway(self):
        client = SAPODataClient(base_url="https://sap.example.test/service", csrf_enabled=False)
        client._session.request = Mock(return_value=Mock(content=b"", status_code=204, ok=True))

        client.post("InvoiceDispSet", {"Vbeln": "4320125278"})

        self.assertNotIn("X-CSRF-Token", client._session.request.call_args.kwargs["headers"])


if __name__ == "__main__":
    unittest.main()
