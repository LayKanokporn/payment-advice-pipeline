"""A tiny stand-in for the accounting system. Amounts are stored as integer cents."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from decimal import Decimal

SCHEMA = """
CREATE TABLE IF NOT EXISTS invoices(
    invoice_no TEXT PRIMARY KEY, customer_id TEXT NOT NULL, currency TEXT NOT NULL,
    open_cents INTEGER NOT NULL CHECK(open_cents >= 0));
CREATE TABLE IF NOT EXISTS postings(
    doc_id TEXT PRIMARY KEY, invoice_no TEXT NOT NULL, cents INTEGER NOT NULL);
"""


def to_cents(amount: Decimal) -> int:
    return int((amount * 100).to_integral_value())


@dataclass(frozen=True)
class Invoice:
    invoice_no: str
    customer_id: str
    currency: str
    open_amount: Decimal


class Ledger:
    def __init__(self, path: str = ":memory:"):
        self._db = sqlite3.connect(path, isolation_level=None, timeout=10)
        self._db.executescript(SCHEMA)

    def add_invoice(self, invoice_no: str, customer_id: str, currency: str, amount: Decimal):
        self._db.execute("INSERT INTO invoices VALUES(?,?,?,?)",
                         (invoice_no, customer_id, currency, to_cents(amount)))

    def get_invoice(self, invoice_no: str) -> Invoice | None:
        row = self._db.execute(
            "SELECT invoice_no, customer_id, currency, open_cents FROM invoices WHERE invoice_no=?",
            (invoice_no,)).fetchone()
        return Invoice(row[0], row[1], row[2], Decimal(row[3]) / 100) if row else None

    def already_posted(self, doc_id: str) -> bool:
        row = self._db.execute("SELECT 1 FROM postings WHERE doc_id=?", (doc_id,)).fetchone()
        return row is not None

    def post(self, doc_id: str, invoice_no: str, amount: Decimal) -> bool:
        """Apply a payment once. Returns False if this doc_id was already posted."""
        cents = to_cents(amount)
        self._db.execute("BEGIN IMMEDIATE")
        try:
            if self.already_posted(doc_id):
                self._db.execute("ROLLBACK")
                return False
            self._db.execute("INSERT INTO postings VALUES(?,?,?)", (doc_id, invoice_no, cents))
            self._db.execute("UPDATE invoices SET open_cents = open_cents - ? WHERE invoice_no=?",
                             (cents, invoice_no))
            self._db.execute("COMMIT")
            return True
        except Exception:
            self._db.execute("ROLLBACK")
            raise
