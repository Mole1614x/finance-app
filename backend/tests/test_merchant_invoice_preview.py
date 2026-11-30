from unittest import TestCase

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.merchant_invoices import router


class InvoicePreviewTests(TestCase):
    def setUp(self):
        app = FastAPI()
        app.include_router(router)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.invoice = {
            "lines": [
                {"description": "Demo product", "quantity": 2, "unit_price_minor": 2100},
                {"description": "Demo service", "quantity": 1, "unit_price_minor": 825},
            ],
            "discount_minor": 25,
            "tax_basis_points": 1800,
        }

    def preview(self):
        return self.client.post("/api/v1/merchants/invoices/preview", json=self.invoice)

    def test_invoice_totals(self):
        response = self.preview()
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertEqual([line["subtotal_minor"] for line in result["lines"]], [4200, 825])
        self.assertEqual(result["subtotal_minor"], 5025)
        self.assertEqual(result["taxable_minor"], 5000)
        self.assertEqual(result["tax_minor"], 900)
        self.assertEqual(result["total_minor"], 5900)
        self.assertTrue(result["simulated"])

    def test_rounds_half_paise_up_once(self):
        self.invoice["lines"] = [{"description": "Demo", "quantity": 1, "unit_price_minor": 1}]
        self.invoice["discount_minor"] = 0
        self.invoice["tax_basis_points"] = 5000
        self.assertEqual(self.preview().json()["tax_minor"], 1)

    def test_rejects_discount_above_subtotal(self):
        self.invoice["discount_minor"] = 5026
        self.assertEqual(self.preview().status_code, 422)

    def test_rejects_fractional_quantity_and_missing_tax_rate(self):
        self.invoice["lines"][0]["quantity"] = 1.5
        self.assertEqual(self.preview().status_code, 422)
        self.invoice["lines"][0]["quantity"] = 2
        del self.invoice["tax_basis_points"]
        self.assertEqual(self.preview().status_code, 422)
