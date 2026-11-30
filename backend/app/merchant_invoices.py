"""Read-only invoice totals for the simulated merchant workflow."""
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, StringConstraints

router = APIRouter(prefix="/api/v1/merchants", tags=["demo merchants"])

MinorAmount = Annotated[int, Field(strict=True, ge=0, le=100_000_000)]
BasisPoints = Annotated[int, Field(strict=True, ge=0, le=10_000)]


class InvoiceLine(BaseModel):
    description: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    quantity: int = Field(strict=True, ge=1, le=1000)
    unit_price_minor: MinorAmount


class InvoiceInput(BaseModel):
    lines: list[InvoiceLine] = Field(min_length=1, max_length=100)
    discount_minor: MinorAmount = 0
    tax_basis_points: BasisPoints


class InvoiceLinePreview(InvoiceLine):
    subtotal_minor: int


class InvoicePreview(BaseModel):
    lines: list[InvoiceLinePreview]
    subtotal_minor: int
    discount_minor: int
    taxable_minor: int
    tax_basis_points: BasisPoints
    tax_minor: int
    total_minor: int
    currency: Literal["INR"] = "INR"
    simulated: Literal[True] = True


@router.post("/invoices/preview", response_model=InvoicePreview)
def preview_invoice(data: InvoiceInput) -> InvoicePreview:
    lines = [
        InvoiceLinePreview(**line.model_dump(), subtotal_minor=line.quantity * line.unit_price_minor)
        for line in data.lines
    ]
    subtotal = sum(line.subtotal_minor for line in lines)
    if data.discount_minor > subtotal:
        raise HTTPException(status_code=422, detail="Discount cannot exceed the subtotal.")
    taxable = subtotal - data.discount_minor
    # Round half up once on the discounted invoice total.
    tax = (taxable * data.tax_basis_points + 5_000) // 10_000
    return InvoicePreview(
        lines=lines,
        subtotal_minor=subtotal,
        discount_minor=data.discount_minor,
        taxable_minor=taxable,
        tax_basis_points=data.tax_basis_points,
        tax_minor=tax,
        total_minor=taxable + tax,
    )
