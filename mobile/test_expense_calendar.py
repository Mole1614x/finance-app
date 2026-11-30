from datetime import date, datetime, timezone
from unittest import TestCase

from mobile.expense_calendar import day_history_bounds


class ExpenseCalendarTests(TestCase):
    def test_leap_day_is_one_full_utc_day(self):
        start, end = day_history_bounds(date(2024, 2, 29))
        self.assertEqual(datetime.fromtimestamp(start, timezone.utc).isoformat(), "2024-02-29T00:00:00+00:00")
        self.assertEqual(datetime.fromtimestamp(end, timezone.utc).isoformat(), "2024-02-29T23:59:59+00:00")

    def test_adjacent_days_never_overlap_at_year_boundary(self):
        _, end = day_history_bounds(date(2026, 12, 31))
        start, _ = day_history_bounds(date(2027, 1, 1))
        self.assertEqual(end + 1, start)
