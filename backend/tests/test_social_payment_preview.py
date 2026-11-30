import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.social_payments import router


class SplitPreviewTests(unittest.TestCase):
    def setUp(self):
        app = FastAPI()
        app.include_router(router)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.payload = {
            "total_minor": 100,
            "participants": ["a", "b", "c"],
            "mode": "equal",
            "paid": {"a": 100},
        }

    def request_preview(self):
        return self.client.post("/api/v1/social-payments/split-preview", json=self.payload)

    def test_suggestions_in_integer_paise(self):
        response = self.request_preview()
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertTrue(result["simulated"])
        self.assertEqual(result["currency"], "INR")
        self.assertEqual(result["shares"], {"a": 34, "b": 33, "c": 33})
        self.assertEqual(result["balances"], {"a": 66, "b": -33, "c": -33})
        self.assertEqual({(item["payer"], item["recipient"], item["amount_minor"])
                          for item in result["settlements"]}, {("b", "a", 33), ("c", "a", 33)})

    def test_inconsistent_paid_total_returns_422(self):
        self.payload["paid"] = {"a": 50}
        response = self.request_preview()
        self.assertEqual(response.status_code, 422)
        self.assertIn("Paid amounts", response.json()["detail"])

    def test_float_amount_returns_422(self):
        self.payload["total_minor"] = 100.0
        self.assertEqual(self.request_preview().status_code, 422)
