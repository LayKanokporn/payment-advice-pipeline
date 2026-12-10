"""Turn OCR text into typed values. Return problems instead of raising."""
from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, InvalidOperation

ALLOWED_CURRENCIES = {"THB", "USD"}
INVOICE_RE = re.compile(r"^[A-Z]{2,4}-\d{4,10}$")
CUSTOMER_RE = re.compile(r"^C\d{4,8}$")


def parse_amount(text: str) -> Decimal | None:
    cleaned = text.strip().replace(",", "")
    if not re.fullmatch(r"\d+(\.\d{1,2})?", cleaned):
        return None
    try:
        value = Decimal(cleaned)
    except InvalidOperation:
        return None
    return value if value > 0 else None


def parse_date(text: str) -> date | None:
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", text.strip())
    if not m:
        return None
    try:
        return date(int(m[1]), int(m[2]), int(m[3]))
    except ValueError:
        return None


def check_fields(raw: dict[str, str], today: date) -> tuple[dict, list[str]]:
    """Return (typed values, problems)."""
    problems: list[str] = []
    typed: dict = {}

    typed["customer_id"] = raw["customer_id"].strip().upper()
    if not CUSTOMER_RE.match(typed["customer_id"]):
        problems.append("customer_id has an unexpected format")

    typed["invoice_no"] = raw["invoice_no"].strip().upper()
    if not INVOICE_RE.match(typed["invoice_no"]):
        problems.append("invoice_no has an unexpected format")

    typed["amount"] = parse_amount(raw["amount"])
    if typed["amount"] is None:
        problems.append("amount is not a positive number with at most 2 decimals")

    typed["currency"] = raw["currency"].strip().upper()
    if typed["currency"] not in ALLOWED_CURRENCIES:
        problems.append("currency is not supported")

    typed["pay_date"] = parse_date(raw["pay_date"])
    if typed["pay_date"] is None:
        problems.append("pay_date is not a real YYYY-MM-DD date")
    elif typed["pay_date"] > today:
        problems.append("pay_date is in the future")
    return typed, problems
