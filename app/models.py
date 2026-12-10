from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal


@dataclass(frozen=True)
class Field:
    """One value read by OCR and how sure the reader is (0.0 to 1.0)."""
    value: str
    confidence: float


# What the OCR step hands over: field name -> Field.
OcrResult = dict[str, Field]

REQUIRED = ("customer_id", "invoice_no", "amount", "currency", "pay_date")


@dataclass
class Outcome:
    doc_id: str
    status: str                      # POSTED | REVIEW | REJECTED | DUPLICATE
    reasons: list[str] = field(default_factory=list)
    amount: Decimal | None = None
    invoice_no: str | None = None
