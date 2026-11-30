from datetime import datetime, timezone
from unittest import TestCase

from backend.app.transaction_search import parse_transaction_search


class TransactionSearchTests(TestCase):
    now = datetime(2028, 3, 8, 10, tzinfo=timezone.utc)

    def test_threshold_is_exact_in_paise(self):
        filters = parse_transaction_search("Show transactions above ₹1,000.05", self.now)
        self.assertEqual(filters.above_minor, 100_005)
        self.assertIsNone(filters.since)

    def test_last_month_includes_leap_day(self):
        filters = parse_transaction_search("show my expenses from last month", self.now)
        self.assertEqual(filters.kind, "spending")
        self.assertEqual(filters.since, int(datetime(2028, 2, 1, tzinfo=timezone.utc).timestamp()))
        self.assertEqual(filters.until, int(datetime(2028, 3, 1, tzinfo=timezone.utc).timestamp()) - 1)

    def test_largest_payment_is_outgoing_and_scoped_to_current_month(self):
        filters = parse_transaction_search("Find my largest payment this month?", self.now)
        self.assertTrue(filters.largest)
        self.assertEqual(filters.kind, "spending")
        self.assertEqual(filters.until, int(self.now.timestamp()))

    def test_unsupported_phrases_fail_instead_of_broadening_search(self):
        for phrase in ("show food expenses last month", "select * from users",
                       "transactions above 1e3", "transactions above ₹1,00"):
            with self.subTest(phrase=phrase), self.assertRaises(ValueError):
                parse_transaction_search(phrase, self.now)
