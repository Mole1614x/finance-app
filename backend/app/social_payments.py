"""Read-only shared-expense previews for the simulated payment platform."""
from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, StringConstraints

from backend.app.expense_splits import SplitMode, allocate_shares, expense_balances, suggest_settlements

router = APIRouter(prefix="/api/v1/social-payments", tags=["demo social payments"])

Participant = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
MinorAmount = Annotated[int, Field(strict=True, ge=0)]


class SplitPreviewRequest(BaseModel):
    total_minor: MinorAmount
    participants: list[Participant] = Field(min_length=1, max_length=100)
    mode: SplitMode
    values: dict[Participant, MinorAmount] | None = Field(default=None, max_length=100)
    paid: dict[Participant, MinorAmount] = Field(min_length=1, max_length=100)


class SuggestedSettlement(BaseModel):
    payer: str
    recipient: str
    amount_minor: int


class SplitPreview(BaseModel):
    shares: dict[str, int]
    balances: dict[str, int]
    settlements: list[SuggestedSettlement]
    currency: str = "INR"
    simulated: bool = True


@router.post("/split-preview", response_model=SplitPreview)
def split_preview(data: SplitPreviewRequest) -> SplitPreview:
    """Calculate shares and settlement suggestions without writing to the ledger."""
    try:
        shares = allocate_shares(data.total_minor, data.participants, data.mode, data.values)
        balances = expense_balances(shares, data.paid)
        settlements = suggest_settlements(balances)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return SplitPreview(
        shares=shares,
        balances=balances,
        settlements=[
            SuggestedSettlement(payer=payer, recipient=recipient, amount_minor=amount)
            for payer, recipient, amount in settlements
        ],
    )
