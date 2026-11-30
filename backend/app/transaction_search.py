"""Allowlisted plain-language filters for simulated transaction history."""
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal

PERIOD = r"(?P<period>this month|last month)"
THRESHOLD = re.compile(
    r"(?:show (?:me )?)?(?:my )?transactions above (?:₹\s*|inr\s+|rs\.?\s+)?"
    r"(?P<amount>(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]{1,2})?)"
    rf"(?: (?:from )?{PERIOD})?"
)
LARGEST = re.compile(rf"(?:find|show) (?:my |the )?largest payment (?:in )?{PERIOD}")
HISTORY = re.compile(rf"(?:find|show) (?:my )?(?P<kind>transactions|payments sent|payments received|expenses) (?:from )?{PERIOD}")


@dataclass(frozen=True)
class SearchFilters:
    kind: str = "all"
    since: int | None = None
    until: int | None = None
    above_minor: int | None = None
    largest: bool = False


def parse_transaction_search(text: str, current: datetime) -> SearchFilters:
    """Accept only supported phrases and convert amounts to exact integer paise."""
    if current.utcoffset() is None:
        raise ValueError("Search dates require a timezone-aware clock.")
    if len(text) > 160:
        raise ValueError("Keep transaction searches within 160 characters.")
    query = " ".join(text.lower().split()).rstrip(".?")
    kind, above_minor, largest = "all", None, False
    if match := THRESHOLD.fullmatch(query):
        above_minor = int(Decimal(match["amount"].replace(",", "")) * 100)
        if above_minor > 100_000_000_000:
            raise ValueError("Search amount is out of range.")
    elif match := LARGEST.fullmatch(query):
        kind, largest = "spending", True
    elif match := HISTORY.fullmatch(query):
        kind = {"transactions": "all", "payments sent": "sent",
                "payments received": "received", "expenses": "spending"}[match["kind"]]
    else:
        raise ValueError("Try 'show expenses last month', 'transactions above ₹1,000', or 'find my largest payment this month'.")
    period = match["period"]
    if period is None:
        return SearchFilters(kind=kind, above_minor=above_minor, largest=largest)
    current = current.astimezone(timezone.utc)
    start = current.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    end = int(current.timestamp())
    if period == "last month":
        end = int(start.timestamp()) - 1
        start = (start - timedelta(days=1)).replace(day=1)
    return SearchFilters(kind, int(start.timestamp()), end, above_minor, largest)
