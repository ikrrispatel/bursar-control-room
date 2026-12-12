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
local accounting contract / separately deployed ERP adapter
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
