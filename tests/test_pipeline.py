from decimal import Decimal

from app.models import Field
from app.pipeline import Pipeline
from tests.conftest import TODAY, ocr


def test_clean_document_is_posted_and_invoice_closed(pipe, ledger):
    out = pipe.process("D1", ocr())
    assert out.status == "POSTED"
    assert ledger.get_invoice("INV-20001").open_amount == Decimal("0")


def test_low_confidence_on_any_required_field_goes_to_review_and_nothing_posts(pipe, ledger):
    doc = ocr()
    doc["amount"] = Field("1,250.50", 0.84)
    out = pipe.process("D1", doc)
    assert out.status == "REVIEW" and "amount" in out.reasons[0]
    assert ledger.get_invoice("INV-20001").open_amount == Decimal("1250.50")


def test_confidence_exactly_at_gate_passes(ledger):
    out = Pipeline(ledger, gate=0.85, today=TODAY).process("D1", ocr(conf=0.85))
    assert out.status == "POSTED"


def test_missing_or_blank_field_goes_to_review(pipe):
    doc = ocr()
    del doc["currency"]
    assert pipe.process("D1", doc).status == "REVIEW"
    assert pipe.process("D2", ocr(invoice_no="  ")).status == "REVIEW"


def test_same_document_twice_is_posted_once(pipe, ledger):
    assert pipe.process("D1", ocr()).status == "POSTED"
    # The invoice is now closed, so a re-run must not post again either way.
    again = pipe.process("D1", ocr())
    assert again.status in ("DUPLICATE", "REVIEW")
    assert ledger.get_invoice("INV-20001").open_amount == Decimal("0")


def test_ledger_post_is_idempotent_per_document(ledger):
    assert ledger.post("D1", "INV-20001", Decimal("100")) is True
    assert ledger.post("D1", "INV-20001", Decimal("100")) is False
    assert ledger.get_invoice("INV-20001").open_amount == Decimal("1150.50")


def test_partial_payment_goes_to_review_not_posted(pipe, ledger):
    out = pipe.process("D1", ocr(amount="500.00"))
    assert out.status == "REVIEW" and "differs" in out.reasons[0]
    assert ledger.get_invoice("INV-20001").open_amount == Decimal("1250.50")


def test_unknown_invoice_wrong_customer_wrong_currency_are_rejected(pipe):
    assert pipe.process("D1", ocr(invoice_no="INV-99999")).reasons == ["invoice not found"]
    assert "customer" in pipe.process("D2", ocr(customer_id="C2002")).reasons[0]
    assert "currency" in pipe.process("D3", ocr(currency="USD")).reasons[0]


def test_bad_formats_go_to_review(pipe):
    for bad in [dict(amount="12.505"), dict(amount="-5"), dict(amount="abc"),
                dict(pay_date="2026-02-30"), dict(pay_date="2026-07-01"),
                dict(currency="EUR"), dict(invoice_no="XYZ")]:
        assert pipe.process("D", ocr(**bad)).status == "REVIEW", bad


def test_ocr_text_is_normalised_before_matching(pipe):
    out = pipe.process("D1", ocr(invoice_no=" inv-20001 ", customer_id="c1001"))
    assert out.status == "POSTED"


def test_money_uses_exact_decimals(ledger):
    ledger.add_invoice("INV-30001", "C1001", "THB", Decimal("0.10"))
    ledger.post("A", "INV-30001", Decimal("0.10"))
    assert ledger.get_invoice("INV-30001").open_amount == Decimal("0")
