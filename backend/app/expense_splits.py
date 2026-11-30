"""Integer-paise allocation and settlement calculation for shared expenses."""
from collections.abc import Mapping, Sequence
from typing import Literal

SplitMode = Literal["equal", "percentage", "custom"]
BASIS_POINTS = 10_000


def _amounts(values: Mapping[str, int]) -> bool:
    return all(member and type(value) is int and value >= 0 for member, value in values.items())


def allocate_shares(
    total_minor: int,
    participants: Sequence[str],
    mode: SplitMode,
    values: Mapping[str, int] | None = None,
) -> dict[str, int]:
    """Allocate exact paise. Percentage weights are in basis points."""
    if type(total_minor) is not int or total_minor <= 0:
        raise ValueError("The expense total must be positive integer paise.")
    members = sorted(set(participants))
    if not members or not members[0] or len(members) != len(participants):
        raise ValueError("Each participant must appear exactly once.")

    if mode == "equal":
        if values is not None:
            raise ValueError("Equal splits do not take explicit amounts.")
        weights = dict.fromkeys(members, 1)
        denominator = len(members)
    elif mode in ("percentage", "custom"):
        if values is None or set(values) != set(members) or not _amounts(values):
            raise ValueError("Every participant needs a nonnegative integer share.")
        denominator = BASIS_POINTS if mode == "percentage" else total_minor
        if sum(values.values()) != denominator:
            raise ValueError("Shares must add up to the full expense.")
        if mode == "custom":
            return {member: values[member] for member in members}
        weights = values
    else:
        raise ValueError("Unsupported split mode.")

    shares = {}
    remainders = {}
    for member in members:
        shares[member], remainders[member] = divmod(total_minor * weights[member], denominator)
    remaining = total_minor - sum(shares.values())
    ranked = sorted(members, key=lambda member: (-remainders[member], member))
    for member in ranked[:remaining]:
        shares[member] += 1
    return shares


def expense_balances(
    shares: Mapping[str, int], paid: Mapping[str, int]
) -> dict[str, int]:
    """Positive balances are owed money. Negative balances owe money."""
    if not shares or not _amounts(shares) or not _amounts(paid) or not set(paid) <= set(shares):
        raise ValueError("Payments and shares must belong to participants.")
    if sum(shares.values()) <= 0 or sum(paid.values()) != sum(shares.values()):
        raise ValueError("Paid amounts must match the expense total.")
    return {member: paid.get(member, 0) - share for member, share in shares.items()}


def suggest_settlements(balances: Mapping[str, int]) -> list[tuple[str, str, int]]:
    """Return deterministic (payer, recipient, paise) settlement suggestions."""
    if any(not member or type(value) is not int for member, value in balances.items()):
        raise ValueError("Balances must be integer paise for named participants.")
    if sum(balances.values()) != 0:
        raise ValueError("Group balances must sum to zero.")
    debtors = sorted((-balance, member) for member, balance in balances.items() if balance < 0)
    creditors = sorted((balance, member) for member, balance in balances.items() if balance > 0)
    transfers = []
    while debtors and creditors:
        debt, payer = debtors.pop()
        credit, recipient = creditors.pop()
        amount = min(debt, credit)
        transfers.append((payer, recipient, amount))
        if debt > amount:
            debtors.append((debt - amount, payer))
        if credit > amount:
            creditors.append((credit - amount, recipient))
    return transfers
