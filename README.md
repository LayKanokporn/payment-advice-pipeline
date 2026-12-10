# payment-advice-pipeline

[![CI](https://github.com/LayKanokporn/payment-advice-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/LayKanokporn/payment-advice-pipeline/actions/workflows/ci.yml) ![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776ab?logo=python&logoColor=white) ![pytest](https://img.shields.io/badge/tested_with-pytest-0a9edc?logo=pytest&logoColor=white)

Reads payment documents that were already OCR'd, decides which are safe to post
automatically, and sends everything else to a person. Posting is exactly-once.

> **Clean-room project.** Written from scratch with invented customers, invoices
> and a toy ledger. No code, data or names from any employer or client. The OCR
> step is simulated: each field arrives with a confidence score, as OCR services return.

## Decision flow

```
document -> all required fields present?   no -> REVIEW
         -> every field confidence >= gate? no -> REVIEW   (gate default 0.85)
         -> formats valid (amount, date, ids)? no -> REVIEW
         -> invoice exists, customer + currency match? no -> REJECTED
         -> amount equals open amount?       no -> REVIEW   (partial/over payment is a human call)
         -> post once per document id        -> POSTED  (or DUPLICATE if seen before)
```

## Decisions

| Choice | Why |
|---|---|
| The weakest field decides the gate | A wrong invoice number is as harmful as a wrong amount |
| Partial payments go to review | How to apply them is a business decision, not a parsing one |
| `Decimal` and integer cents, never float | Money must add up exactly |
| Posting is one transaction keyed by document id | A re-run cannot post twice |
| Logs hold ids and reasons, not document text | Logs get copied around |

## Run

```bash
pip install -r requirements-dev.txt
pytest -q
python -m examples.demo
```

12 tests. I also broke each safeguard on purpose (gate, amount check, customer
check, idempotent posting, future-date check) and confirmed a test failed each time.

## Limits

- The gate value is a parameter. Choosing it for real data means measuring OCR
  accuracy on real documents, which this demo cannot do.
- One currency per invoice, no tolerance for small differences, no multi-invoice payments.
- SQLite stands in for an accounting system.
