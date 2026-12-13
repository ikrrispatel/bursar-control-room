# Bursar Control Room V2 Architecture

```text
untrusted document bytes
        │ bounded parser adapters (LiteParse → Docling fallback)
        ▼
text + evidence spans + confidence + review flag
        │ deterministic Decimal rules, duplicate fingerprint, PO matching
        ▼
durable case transition log ── human approval gate
        │ idempotency key + accounting response
        ▼
local accounting contract / separately deployed ERPNext adapter
        │
        ▼
hash-verifiable audit evidence and read-only inspection UI
```

The document parser may extract candidates, but cannot authorize a financial
operation. `app/financial/validation.py` is the authority for money arithmetic;
`app/bursar/durable.py` is the executable local recovery/idempotency kernel;
`app/accounting/contracts.py` defines the external accounting boundary.

The current repository remains a local reference implementation. SQLite provides
durability and concurrent single-process access. PostgreSQL/Temporal are future
deployment options, not claimed capabilities of the checked-in implementation.

`app/accounting/erpnext.py` is a network adapter, not an embedded ERPNext copy. It
validates balanced Decimal requests, looks up the stable idempotency remark,
creates and submits a Journal Entry, retries transient failures, and reconciles
the resulting GL Entry rows. The public-document OCR path uses RapidOCR only for
image inputs; its measured corpus performance is recorded in
`reports/public-eval-100.json` and is not represented as production accuracy.
