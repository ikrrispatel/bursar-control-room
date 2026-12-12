# Claim Ledger

| Claim | Verification command | Evidence | Boundary |
|---|---|---|---|
| 359 tests pass | `./.venv/bin/pytest -q` | terminal result, `tests/` | Local Python 3.13 only; one dependency warning. |
| Extraction is deterministic and evidence-bearing | `./.venv/bin/pytest -q tests/test_extraction_v2.py` | `tests/test_extraction_v2.py` | Text fixture; PDF/OCR path still needs representative metrics. |
| Workflow recovers without duplicate accounting effect | `./.venv/bin/pytest -q tests/test_durable_workflow.py` | `tests/test_durable_workflow.py` | Single SQLite process; not multi-node proof. |
| Accounting contract is idempotent | `./.venv/bin/pytest -q tests/test_accounting_contract.py` | `app/accounting/sandbox.py` | Local sandbox, not ERP provider evidence. |
| V2 benchmark numbers | `./.venv/bin/python benchmarks/run_bursar_v2.py` | `reports/benchmark-v2.json` | Synthetic text and local SQLite; no production claim. |
| Security boundary | `./.venv/bin/python scripts/security_audit.py` | `SECURITY.md`, threat model | Preserved Git history contains a secret-like historical value; release blocked pending remediation decision. |
