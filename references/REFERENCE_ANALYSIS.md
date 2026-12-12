# Reference Architecture Analysis

| Reference | Relevant pattern | Adopted boundary | Not copied |
|---|---|---|---|
| Temporal | Durable workflow history, retries, timers, replay, activity separation. | Model explicit persisted transitions, retry metadata, checkpoints, and replayable events in the existing repository. | Temporal server/runtime; no framework adoption without a measured need. |
| ERPNext | Broad accounting/ERP domain and independently deployable ERP service. | Treat accounting as a contract boundary with validated requests and parsed responses. | GPL source and internal implementation. |
| Odoo | Mature accounting/invoicing and PostgreSQL-backed ERP deployment. | Use as a reference for ledger/reconciliation concepts and external-service separation. | LGPL source and deployment complexity. |
| Docling | Unified document representation, PDF/table parsing, OCR-capable pipelines. | Use existing dependency through a bounded parser adapter and preserve page/field provenance. | No source copying or unsupported accuracy claims. |
| EasyOCR | OCR fallback pattern for image/scanned documents. | Keep OCR behind an optional adapter; deterministic text/PDF parsing remains first path. | Model assets and code are not vendored. |
| Tally.Py | Accounting-oriented Python integration naming and domain boundary. | Use only as an adapter/contract comparison if its exact source/license permits. | No reuse until exact repository/license review is complete. |

## Improvement matrix

| Existing gap | V2 mechanism | Evidence |
|---|---|---|
| Stub extraction | Structured parser + evidence spans + confidence + review gate | Labeled fixtures, field metrics, latency report |
| Fixture workflow | Persistent transition log + idempotency + recovery | Crash/restart and concurrent-case tests |
| Fake ERP post | Local accounting sandbox contract + external adapter protocol | Contract tests and reconciliation report |
| Distributed financial rules | Decimal domain kernel and invariant tests | Property tests and exception taxonomy |
| Weak auditability | Hash-chained events with verification | Tamper test and audit verification command |
| Unsupported operations UI | Persisted-state inspection with explicit fixture labels | Browser tests and claim ledger |
