# Status

## Current phase

Safe security and engineering improvements published to `main`; extraction, financial invariants, durable recovery, local accounting contract, ERPNext adapter, public-document evaluation, and reliability evidence are preserved. The release scope is explicitly human-verified workflow execution and reconciliation with assisted extraction. Full portfolio completion remains blocked by the preserved historical credential finding and held-out evaluation limitations.

## Completed

- Cloned `ikrrispatel/bursar-control-room` at existing `main` history.
- Serena onboarding completed; project memories written.
- Locked dependencies verified and installed in `.venv` with Python 3.13.
- Baseline: `./.venv/bin/pytest -q` → 347 passed, 1 warning.
- V2 focused tests cover extraction, financial validation, accounting idempotency, audit tamper detection, durable recovery/concurrency, and repository idempotency.
- Final local suite before this remediation: `./.venv/bin/pytest -q` → 364 passed, 1 warning; extraction-focused suite now covers Portuguese labels, dates, money, receipt totals, and localized line items.
- `ruff check app tests scripts` → pass; `git diff --check` → pass.
- `./.venv/bin/python scripts/security_audit.py` → pass.
- V2 benchmark recorded in `reports/benchmark-v2.json`; synthetic text and single-node SQLite limitations are explicit.
- Docker healthcheck, V2 architecture, claim ledger, threat model, and quality manifest added.
- Confirmed audit findings in `app/services/erp_mock.py`, `app/services/extraction.py`, and `app/bursar/workflow.py`.
- Added architecture plan, decisions, and reference/license evidence files.
- Upgraded the locked dependency graph; final Trivy vulnerability scan reports 0 advisories.
- Scanned all 36 reachable commits for historical secret exposure without printing values; one non-placeholder legacy `SWITCH_PASSWORD` candidate remains in preserved history.
- Evaluated 100 CC BY Portuguese invoice/receipt images through the actual RapidOCR plus extraction pipeline; results are recorded without imputation in `reports/public-eval-100.json`.
- Re-ran separate 100-document development and held-out slices after multilingual remediation; results are recorded in `reports/public-eval-development-100.json` and `reports/public-eval-heldout-100.json`.
- Researched Docling, PaddleOCR, EasyOCR, Tesseract, and UniLM/LayoutLMv3; only RapidOCR remains in the runtime because it is reproducible on the current ARM64 environment and the isolated PaddleOCR inference experiment did not return within the bounded test window.
- Completed independent review across financial correctness, extraction, ERPNext, idempotency, persistence, audit integrity, security, methodology, performance, and reproducibility (`reports/independent-review.md`).
- Validated a real ERPNext v16.63.0 sandbox post: external ID `ACC-JV-2026-00003`, repeat request `already_posted`, and GL reconciliation true.
- Benchmarked durable SQLite transitions at 100/1, 100/4, and 500/16 workload/worker configurations.
- Browser smoke rendered the Streamlit dashboard and verified fixture/simulation labels and persisted case state (`reports/ui-browser-smoke.md`).
- Final checks: 364 tests passed, Ruff passed, security audit passed, Gitleaks passed, `uv lock --check` passed, `git diff --check` passed, and Trivy reported 0 vulnerabilities/0 Dockerfile misconfigurations.
- Final remediation adds a fail-closed posting boundary: no approval, missing reviewer fields, missing/incomplete extraction, or mismatched extracted values can reach accounting. Direct boundary tests cover missing vendor, incorrect amount, unauthorized approval, duplicate protection, and interrupted resume.
- Final completion pass adds structured Switch approval verification, reviewer-authenticated identity binding, correction reasons/evidence, original-versus-corrected field audit events, SQLite LangGraph checkpoints, chained/serialized JSONL audit writes, and ERPNext idempotency-key validation plus per-key serialization.
- Added `langgraph-checkpoint-sqlite==3.2.0` with `aiosqlite==0.22.1` and `sqlite-vec==0.1.9`; the lockfile was regenerated and the dependency is used only for durable API workflow checkpoints.
- Full completion-pass suite: `./.venv/bin/pytest -q` → 377 passed; Ruff across `app benchmarks scripts tests` passed. Submission verification and SQLite reliability benchmarks passed.
- Current benchmark run on macOS ARM64/Python 3.13.18: synthetic extraction 41,945.13 documents/s and SQLite transitions 5,332.98 cases/s at 250 iterations; reliability measured 3,679.28 cases/s (100/1), 3,688.43 (100/4), and 4,013.97 (500/16), with duplicate accounting effects replayed exactly. These remain local synthetic/reference measurements.
- Proposed scope is recorded in `docs/RELEASE_SCOPE.md`; the repository description proposal is recorded in `reports/repository-description-proposal.md`. The dashboard now labels fixture data and ledger output as simulation and exposes the accounting gate rather than a simulated posting path.
- Full post-remediation suite: `./.venv/bin/pytest -q` → 373 passed. Historical candidate commit `f2035128ce778467a518d805734dbd8c0c5eab19` was confirmed present in the current public GitHub repository history by read-only API lookup; the value was not exposed.

## Open blockers

- Historical Git history contains one non-placeholder secret-like value in an old `.env.example` commit; credential-owner rotation/exception decision is required before publication.
- Held-out evaluation remains below the original target: invoice-number F1 0.429, vendor document accuracy 0.57, total F1 0.485, document required-field accuracy 0.02, and mean absolute monetary error 17174.04. The corpus mixes heterogeneous receipts/payment slips with invoice identifiers that are not semantically consistent. These results are preserved and are not a release-quality OCR claim.
- The ERPNext evidence is an isolated disposable sandbox, not a production integration; external credentials and operational deployment evidence remain unavailable.
- Safe new commits were published to `main` under the standing ProjectForge publication authorization after the new-commit security review passed. The historical credential finding remains unresolved and was not represented as remediated.
- Strict ProjectForge portfolio/publication gate remains red because the manifest correctly retains the historical credential finding and the original extraction target gap; no findings were suppressed. The independent review's fixable high/medium findings were remediated.
- Final `project_quality_gate.sh --stage portfolio`: executable gates passed; manifest intentionally failed only on `security.status=in_progress` and the non-empty historical-credential critical finding. This correctly prevents a false completed-project claim while allowing safe independent improvements to publish.
- Removed obsolete Mattermost username/password fallback from active configuration and transport paths. Only provider-issued `SWITCH_TOKEN` is accepted; no password login endpoint remains callable by the application.

## Publication verification

- Published HEAD before this evidence update: `d1f6533 ci(bursar): align workflow with Python 3.13 pin`.
- GitHub Actions CI for `d1f6533`: success (run `49050725856`, https://github.com/ikrrispatel/bursar-control-room/actions/runs/49050725856).
- Repository metadata was updated in place: the approved description and nine accurate topics are public; no code or history was rewritten.
- Profile synchronization was applied as one README row in `ikrrispatel/ikrrispatel` commit `1f940bf`; pins and unrelated profile content were unchanged.
- No versioned release was created because the strict publication gate remains blocked by the unresolved historical credential finding.
- No force-push or history rewrite was used.
- New commit range: no Gitleaks findings; active Mattermost transport accepts only `SWITCH_TOKEN`; no password-login endpoint remains callable.

## Next action

Credential owner revokes/rotates the historical Mattermost/Switch secret and records the provider-side decision. No further OCR framework research is planned.

## Handoff commit

- Final publication evidence is committed after this status update and will be CI-verified before handoff.
