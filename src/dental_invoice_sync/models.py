from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field


class TreatmentLine(BaseModel):
    model_config = ConfigDict(frozen=True)

    tooth: str
    code: str
    description: str
    unit_price: Decimal | None = None
    quantity: Decimal
    line_total: Decimal


class Invoice(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    invoice_number: str
    invoice_date: date
    visit_date: date
    provider_name: str
    provider_address: str = ""
    dentist: str = ""
    issuer: str = ""
    total: Decimal | None = None
    currency: str = "EUR"
    treatments: list[TreatmentLine] = Field(min_length=1)
    source_file: Path
    parser: str
    warnings: list[str] = Field(default_factory=list)
