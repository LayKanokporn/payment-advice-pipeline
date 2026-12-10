"""python -m examples.demo   (decisions are logged as JSON on stderr)"""
from datetime import date
from decimal import Decimal

from app.ledger import Ledger
from app.models import Field
from app.pipeline import Pipeline


def doc(conf=0.97, **over):
    base = {"customer_id": "C1001", "invoice_no": "INV-20001", "amount": "1,250.50",
            "currency": "THB", "pay_date": "2026-06-10"}
    base.update(over)
    return {k: Field(v, conf) for k, v in base.items()}


ledger = Ledger()
for n, amt in [("INV-20001", "1250.50"), ("INV-20002", "980.00"), ("INV-20003", "300.00")]:
    ledger.add_invoice(n, "C1001", "THB", Decimal(amt))
pipe = Pipeline(ledger, today=date(2026, 6, 15))

cases = {
    "clean": doc(),
    "blurry scan": doc(conf=0.60, invoice_no="INV-20002", amount="980.00"),
    "partial payment": doc(invoice_no="INV-20003", amount="100.00"),
    "unknown invoice": doc(invoice_no="INV-77777"),
}
for name, d in cases.items():
    out = pipe.process(f"DOC-{name.replace(' ', '-')}", d)
    print(f"{name:16} -> {out.status:9} {'; '.join(out.reasons)}")
