"""UTC dates shared by the native expense calendar and history filters."""
from datetime import date, datetime, time, timedelta, timezone


def day_history_bounds(day: date) -> tuple[int, int]:
    """Return inclusive Unix-second limits for one calendar day."""
    start = datetime.combine(day, time.min, timezone.utc)
    end = start + timedelta(days=1)
    return int(start.timestamp()), int(end.timestamp()) - 1
