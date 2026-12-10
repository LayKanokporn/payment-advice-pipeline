"""Gate, validate, match, post. Anything doubtful goes to a person, never to the ledger."""
from __future__ import annotations

from datetime import date

from .ledger import Ledger
from .log import log
from .models import REQUIRED, OcrResult, Outcome
from .validate import check_fields

DEFAULT_GATE = 0.85


class Pipeline:
    def __init__(self, ledger: Ledger, gate: float = DEFAULT_GATE, today: date | None = None):
        self.ledger = ledger
        self.gate = gate
        self.today = today or date.today()

    def process(self, doc_id: str, ocr: OcrResult) -> Outcome:
        # 1. Required fields present
        missing = [f for f in REQUIRED if f not in ocr or not ocr[f].value.strip()]
        if missing:
            return self._done(Outcome(doc_id, "REVIEW", [f"missing fields: {', '.join(missing)}"]))

        # 2. Confidence gate: the weakest required field decides
        weak = sorted(f for f in REQUIRED if ocr[f].confidence < self.gate)
        if weak:
            return self._done(Outcome(
                doc_id, "REVIEW", [f"low confidence (< {self.gate:.2f}): {', '.join(weak)}"]))

        # 3. Format checks
        typed, problems = check_fields({f: ocr[f].value for f in REQUIRED}, self.today)
        if problems:
            return self._done(Outcome(doc_id, "REVIEW", problems))

        # 4. Business checks against the ledger
        inv = self.ledger.get_invoice(typed["invoice_no"])
        out = Outcome(doc_id, "REJECTED", amount=typed["amount"], invoice_no=typed["invoice_no"])
        if inv is None:
            out.reasons.append("invoice not found")
            return self._done(out)
        if inv.customer_id != typed["customer_id"]:
            out.reasons.append("customer does not match the invoice")
            return self._done(out)
        if inv.currency != typed["currency"]:
            out.reasons.append("currency does not match the invoice")
            return self._done(out)
        if typed["amount"] != inv.open_amount:
            # Partial and over payments need a person to decide how to apply them.
            out.status = "REVIEW"
            out.reasons.append(
                f"amount {typed['amount']} differs from open amount {inv.open_amount}")
            return self._done(out)

        # 5. Post exactly once
        if not self.ledger.post(doc_id, typed["invoice_no"], typed["amount"]):
            out.status = "DUPLICATE"
            out.reasons.append("this document was already posted")
            return self._done(out)
        out.status = "POSTED"
        return self._done(out)

    def _done(self, out: Outcome) -> Outcome:
        # Log ids and reasons only. Amounts of REVIEW items stay out of the log line text.
        level = "INFO" if out.status in ("POSTED", "DUPLICATE") else "WARNING"
        log(level, "document_processed", doc_id=out.doc_id, status=out.status,
            reasons=out.reasons, invoice_no=out.invoice_no)
        return out
