# Status

## Current phase

Research and architecture complete; extraction, financial invariants, durable recovery, local accounting contract, ERPNext adapter, public-document evaluation, and reliability evidence are implemented. Portfolio/publication release remains blocked by preserved historical credential exposure and weak multilingual extraction evidence.

## Completed

- Cloned `ikrrispatel/bursar-control-room` at existing `main` history.
- Serena onboarding completed; project memories written.
- Locked dependencies verified and installed in `.venv` with Python 3.13.
- Baseline: `./.venv/bin/pytest -q` → 347 passed, 1 warning.
- V2 focused tests cover extraction, financial validation, accounting idempotency, audit tamper detection, durable recovery/concurrency, and repository idempotency.
- Final local suite: `./.venv/bin/pytest -q` → 359 passed, 1 warning.
- `ruff check app tests scripts` → pass; `git diff --check` → pass.
- `./.venv/bin/python scripts/security_audit.py` → pass.
- V2 benchmark recorded in `reports/benchmark-v2.json`; synthetic text and single-node SQLite limitations are explicit.
- Docker healthcheck, V2 architecture, claim ledger, threat model, and quality manifest added.
- Confirmed audit findings in `app/services/erp_mock.py`, `app/services/extraction.py`, and `app/bursar/workflow.py`.
- Added architecture plan, decisions, and reference/license evidence files.
- Upgraded the locked dependency graph; final Trivy vulnerability scan reports 0 advisories.
- Scanned all 36 reachable commits for historical secret exposure without printing values; one non-placeholder legacy `SWITCH_PASSWORD` candidate remains in preserved history.
- Evaluated 100 CC BY Portuguese invoice/receipt images through the actual RapidOCR plus extraction pipeline; results are recorded without imputation in `reports/public-eval-100.json`.
- Validated a real ERPNext v16.63.0 sandbox post: external ID `ACC-JV-2026-00003`, repeat request `already_posted`, and GL reconciliation true.
- Benchmarked durable SQLite transitions at 100/1, 100/4, and 500/16 workload/worker configurations.
- Browser smoke rendered the Streamlit dashboard and verified fixture/simulation labels and persisted case state (`reports/ui-browser-smoke.md`).
- Final checks: 364 tests passed, Ruff passed, security audit passed, Gitleaks passed, `uv lock --check` passed, `git diff --check` passed, and Trivy reported 0 vulnerabilities/0 Dockerfile misconfigurations.

## Open blockers

- Historical Git history contains one non-placeholder secret-like value in an old `.env.example` commit; credential-owner rotation/exception decision is required before publication.
- Public evaluation shows the current English-oriented extractor is not yet suitable for the Portuguese corpus: vendor accuracy 0, total F1 0.20, mean absolute monetary error 1323.82, and document required-field accuracy 0.
- Gitleaks detects generated `.venv` artifacts unless excluded; source audit passes, and `.gitleaks.toml` excludes only the ignored environment.
- The ERPNext evidence is an isolated disposable sandbox, not a production integration; external credentials and operational deployment evidence remain unavailable.
- Public GitHub publication is not authorized.
- Strict ProjectForge advanced gate remains red only because the manifest correctly retains the historical credential finding, the measured multilingual extraction gap, and independent review as unresolved; no findings were suppressed.

## Next action

Next action: obtain the credential owner's rotation/exception decision, improve or scope multilingual extraction against a licensed corpus, and complete independent product/security review before marking portfolio/publication gates complete.

## Handoff commit

- Current HEAD: `feat(v2): add auditable extraction and durable workflow kernel` (local branch ahead of `origin/main`; no publication performed).
