from datetime import datetime, timedelta, timezone
from unittest import TestCase
from uuid import UUID

from backend.app.payment_schedule import execution_key, occurrence_at


class PaymentScheduleTests(TestCase):
    def test_month_end_recovers_anchor_after_short_month(self):
        start = datetime(2028, 1, 31, 9, tzinfo=timezone.utc)
        self.assertEqual(occurrence_at(start, "monthly", 1), start.replace(month=2, day=29))
        self.assertEqual(occurrence_at(start, "monthly", 2), start.replace(month=3))

    def test_yearly_leap_day_recovers_in_next_leap_year(self):
        start = datetime(2028, 2, 29, tzinfo=timezone.utc)
        self.assertEqual(occurrence_at(start, "yearly", 1), start.replace(year=2029, day=28))
        self.assertEqual(occurrence_at(start, "yearly", 4), start.replace(year=2032))

    def test_one_time_and_fixed_interval_schedules(self):
        start = datetime(2028, 1, 1, tzinfo=timezone.utc)
        self.assertEqual(occurrence_at(start, "once", 0), start)
        self.assertIsNone(occurrence_at(start, "once", 1))
        self.assertEqual(occurrence_at(start, "daily", 2), start + timedelta(days=2))
        self.assertEqual(occurrence_at(start, "weekly", 2), start + timedelta(days=14))
        self.assertEqual(occurrence_at(start, "custom_days", 2, interval_days=9), start + timedelta(days=18))

    def test_rejects_naive_dates_and_invalid_intervals(self):
        with self.assertRaises(ValueError):
            occurrence_at(datetime(2028, 1, 1), "daily", 0)
        start = datetime(2028, 1, 1, tzinfo=timezone.utc)
        for days in (None, 0, 367, True):
            with self.subTest(days=days), self.assertRaises(ValueError):
                occurrence_at(start, "custom_days", 0, interval_days=days)
        with self.assertRaises(ValueError):
            occurrence_at(start, "weekly", 0, interval_days=7)

    def test_execution_keys_are_timezone_invariant_and_distinct_by_occurrence(self):
        schedule = UUID(int=1)
        due = datetime(2028, 1, 1, 9, tzinfo=timezone.utc)
        india = timezone(timedelta(hours=5, minutes=30))
        self.assertEqual(execution_key(schedule, due), execution_key(schedule, due.astimezone(india)))
        self.assertNotEqual(execution_key(schedule, due), execution_key(schedule, due + timedelta(days=1)))
        self.assertNotEqual(execution_key(schedule, due), execution_key(UUID(int=2), due))
