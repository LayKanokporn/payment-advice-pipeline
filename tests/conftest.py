from datetime import date
from decimal import Decimal

import pytest

from app.ledger import Ledger
from app.models import Field
from app.pipeline import Pipeline

TODAY = date(2026, 6, 15)


def ocr(conf=0.97, **over):
    base = {"customer_id": "C1001", "invoice_no": "INV-20001", "amount": "1,250.50",
            "currency": "THB", "pay_date": "2026-06-10"}
    base.update(over)
    return {k: Field(v, conf) for k, v in base.items()}


@pytest.fixture
def ledger():
    led = Ledger()
    led.add_invoice("INV-20001", "C1001", "THB", Decimal("1250.50"))
    return led


@pytest.fixture
def pipe(ledger):
    return Pipeline(ledger, today=TODAY)
