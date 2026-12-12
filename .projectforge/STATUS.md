# Status

## Current phase

Research and architecture complete; extraction, financial invariants, durable recovery, and local accounting contract are implemented. Final release evidence remains blocked.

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

## Open blockers

- No external accounting sandbox credentials or service are available; local contract is clearly labeled sandbox.
- Trivy reports 169 dependency findings in the locked transitive set; upgrade/remediation requires compatibility review.
- Gitleaks detects generated `.venv` artifacts unless excluded; source audit passes, and `.gitleaks.toml` excludes only the ignored environment.
- Historical Git history contains a secret-like value in an old `.env.example` commit; history rewrite or release exception is required before publication.
- Public GitHub publication is not authorized.

## Next action

Next action: resolve dependency advisories and historical-secret release decision, then add representative labeled real-document metrics and an external accounting sandbox contract before marking advanced/portfolio gates complete.

## Handoff commit

- Current HEAD: `feat(v2): add auditable extraction and durable workflow kernel` (local branch ahead of `origin/main`; no publication performed).
