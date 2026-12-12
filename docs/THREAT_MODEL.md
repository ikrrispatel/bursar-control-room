# Bursar V2 Threat Model

## Assets

- Invoice and supporting-document content, vendor identity, account details, approval decisions, ledger transaction identifiers, and audit history.

## Trust boundaries

1. Upload/API client → bounded upload validation and authenticated routes.
2. Document bytes/text → parser sandbox boundary; content is untrusted data, never instructions.
3. Extraction/model adapter → deterministic financial validation and human approval gate.
4. Workflow service → SQLite durable repository with idempotency constraints.
5. Accounting service → local sandbox or separately deployed ERP contract; no university system access.

## Threats and controls

| Threat | Control | Evidence |
|---|---|---|
| Malicious/oversized upload | type, count, size, generated filenames, parser timeout | `tests/test_security_remediation.py` |
| Prompt injection in invoice text | extraction treats document text as data; model output is schema-validated and cannot decide | `app/agents/providers.py`, deterministic extraction tests |
| Unauthorized approval | server-derived finance reviewer identity and role check | `tests/test_security_remediation.py` |
| Duplicate payment | invoice fingerprint, durable idempotency, unique accounting effect | `app/financial/validation.py`, `app/bursar/durable.py` |
| Crash after external post | persisted idempotency key and accounting response contract | `tests/test_durable_workflow.py` |
| Audit tampering | hash-chain verification primitive | `app/services/audit_chain.py` |
| Secret exposure | environment-only configuration; no credentials in source | `.env.example`, security scan findings |

## Residual risks

- The local sandbox is not an external ERP and cannot prove provider availability or production reconciliation.
- SQLite is a single-node durable store; multi-node deployment requires PostgreSQL/Temporal evaluation and operational testing.
- Historical Git history contains a secret-like `.env.example` value; publication remains blocked until the history is remediated or explicitly accepted by release review.
