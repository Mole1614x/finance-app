from unittest import TestCase
from unittest.mock import patch
from mobile.api import AuthClient


class FeatureApiTests(TestCase):
    def setUp(self):
        self.client = AuthClient()

    def test_search(self):
        with patch.object(self.client, "call") as call:
            self.client.search_transactions("Show expenses last month", 20)
            call.assert_called_once_with("/search?offset=20", {"query": "Show expenses last month"},
                                         namespace="/api/v1/transactions")

    def test_sessions(self):
        with patch.object(self.client, "call") as call:
            self.client.active_sessions()
            call.assert_called_once_with("/sessions", method="GET")
            call.reset_mock()
            self.client.revoke_session("session-id")
            call.assert_called_once_with("/sessions/session-id", method="DELETE")
            call.reset_mock()
            self.client.revoke_all_sessions()
            call.assert_called_once_with("/sessions", method="DELETE")

    def test_invoice_preview(self):
        lines = [{"description": "Demo", "quantity": 2, "unit_price_minor": 500}]
        with patch.object(self.client, "call") as call:
            self.client.invoice_preview(lines, 100, 1800)
            call.assert_called_once_with("/invoices/preview", {
                "lines": lines, "discount_minor": 100, "tax_basis_points": 1800,
            }, namespace="/api/v1/merchants")
