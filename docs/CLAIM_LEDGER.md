# Claim Ledger

| Claim | Verification command | Evidence | Boundary |
|---|---|---|---|
| 359 tests pass | `./.venv/bin/pytest -q` | terminal result, `tests/` | Local Python 3.13 only; one dependency warning. |
| Extraction is deterministic and evidence-bearing | `./.venv/bin/pytest -q tests/test_extraction_v2.py` | `tests/test_extraction_v2.py` | Text fixture; PDF/OCR path still needs representative metrics. |
| Workflow recovers without duplicate accounting effect | `./.venv/bin/pytest -q tests/test_durable_workflow.py` | `tests/test_durable_workflow.py` | Single SQLite process; not multi-node proof. |
| Accounting contract is idempotent | `./.venv/bin/pytest -q tests/test_accounting_contract.py` | `app/accounting/sandbox.py` | Local sandbox, not ERP provider evidence. |
| V2 benchmark numbers | `./.venv/bin/python benchmarks/run_bursar_v2.py` | `reports/benchmark-v2.json` | Synthetic text and local SQLite; no production claim. |
| Dependency vulnerability scan | `trivy fs --scanners vuln .` | `reports/security-remediation.md`, `uv.lock` | Final scan reported zero advisories for the resolved filesystem; rerun for future lock changes. |
| Historical credential review | `git rev-list --all` plus redacted `.env.example` scan | `reports/security-remediation.md` | One non-placeholder historical candidate remains preserved; value withheld and rotation needs the credential owner. |
| External accounting posting | `./.venv/bin/pytest -q tests/test_erpnext_gateway.py` plus disposable ERPNext run | `app/accounting/erpnext.py`, `reports/erpnext-live-evidence.json` | Local sandbox only; no university or production ERP access. |
| Public document evaluation | `./.venv/bin/python benchmarks/evaluate_public_invoices.py ...` | `reports/public-eval-100.json` | CC BY Portuguese corpus; low scores are measured limitations, not capability claims; line items are unscored. |
| Multilingual extraction review | Focused parser tests plus separate development/held-out evaluation runs | `references/MULTILINGUAL_EXTRACTION_REVIEW.md`, `reports/independent-review.md` | RapidOCR retained; PaddleOCR was isolated experimentally and rejected after bounded ARM64 inference did not return. |
| Independent final review | Review checklist against code, tests, sandbox transaction, benchmarks, and security scans | `reports/independent-review.md` | Review cannot clear the historical credential or unmet extraction targets without new evidence. |
| Durable reliability benchmark | `./.venv/bin/python benchmarks/run_reliability.py` | `reports/reliability-benchmark.json` | One local SQLite process; does not establish multi-node or network-ERP throughput. |
| Security boundary | `./.venv/bin/python scripts/security_audit.py` | `SECURITY.md`, threat model | Preserved Git history contains a secret-like historical value; release blocked pending rotation/exception decision. |
