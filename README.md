<div align="center">
  <img src="assets/bursar-logo.svg" alt="Bursar Control Room" width="520">
  <h1>AI investigates. Humans authorize.</h1>
  <p>Switch-centered, human-gated invoice review for procurement teams.</p>
  <p>
    <a href="https://youtu.be/zcZrPnxpJew">▶ Watch the 46-second demo</a>
    · <a href="DEMO.md">Read the verified demo path</a>
  </p>
  <p>
    <a href="https://github.com/ikrrispatel/bursar-control-room/actions/workflows/ci.yml"><img src="https://github.com/ikrrispatel/bursar-control-room/actions/workflows/ci.yml/badge.svg" alt="CI status"></a>
    <img src="https://img.shields.io/badge/Python-3.12%2B-3776AB" alt="Python 3.12 or newer">
    <img src="https://img.shields.io/badge/License-MIT-2F855A" alt="MIT license">
  </p>
</div>

## What it does

### V2 engineering boundary

The V2 work adds a deterministic extraction result with field evidence and
human-review uncertainty, a Decimal-based financial validation kernel, a
SQLite durable transition/idempotency kernel, a local accounting contract, and
tamper-detection primitives. Extraction is assistive and cannot post: an
authorized reviewer must verify vendor, invoice number, total, currency, and a
review note before accounting. OCR corrections require a reason and supporting
evidence; the authenticated reviewer identity and original/corrected values are
audited. These are reproducible local capabilities. The
local accounting sandbox is not an external ERP, synthetic benchmarks are not
production capacity claims, and the repository does not access university
financial systems. See [the proposed release scope](docs/RELEASE_SCOPE.md),
[the claim ledger](docs/CLAIM_LEDGER.md),
[architecture](docs/V2_ARCHITECTURE.md), and [threat model](docs/THREAT_MODEL.md)
for current evidence and limitations.

Bursar turns invoice review into a visible team-room workflow: a requester posts
synthetic intake in the Switch-connected **Bursar Control Room**, the named
`bursar-reviewer` teammate contributes five typed checks, and an authorized
finance reviewer decides in the same room. The ledger is locked before the
decision and a simulated ledger result is created only after approval or a
reasoned override.

The five controls are extraction, duplicate detection, evidence completeness,
purchase-order/delivery matching, and risk. Every case retains an evidence
passport, audit event, and ordered timeline. Mattermost/Switch is the workflow
surface; the Streamlit dashboard is read-only inspection.

The verified live approval path uses the Console-compatible Mattermost relay
bridged into the existing Switch room. The clone-reproducible offline path uses
deterministic synthetic fixtures. Fixture mode is not real document extraction.
The separate external client connection to the Console-managed agent is not
claimed: current standalone Switch agent clients use WebSocket, SSE is
legacy/deprecated compatibility transport, and Switch Console or its sidecar
owns the managed watcher and connection. The historical attempted connection
returned HTTP 410; this does not invalidate the verified Mattermost workflow.

## Foundation workflow

The workflow accepts invoice support documents and runs them through a finance
control graph:

```text
upload
  -> parse with LiteParse / Docling
  -> normalize AP documents
  -> validate schema and business rules
  -> duplicate check
  -> PO / delivery matching
  -> exception and fraud controls
  -> mandatory human field verification
  -> payment and ERP sync planning
  -> idempotent accounting post / reconciliation
  -> audit log
```

It is intended for engineers, AP managers, controllers, ERP consultants, and
finance automation reviewers who want a runnable reference implementation of an
invoice-to-pay agent.

## Judge-facing architecture

```text
Human in Switch room
  -> bursar-reviewer visible agent response
  -> typed findings and deterministic duplicate/evidence/matching checks
  -> finance reviewer decision in the same room
  -> audit + case timeline
  -> simulated ledger result only after approve/override
```

The verified live path is the Console-compatible Mattermost relay bridged into
the existing Switch room. A clean case completed intake, five findings, human
approval, `human_decision_recorded`, and `ledger_result`; post-exit persistence
was independently verified with 1 audit event, 13 timeline events, and 1
ledger entry. The separate external client connection to the Console-managed
agent is not claimed. Current standalone Switch agent clients use WebSocket;
SSE is legacy/deprecated compatibility transport. Switch Console or its
sidecar owns the managed agent watcher and connection. The attempted external
connection returned HTTP 410, which is historical evidence of that ownership,
not a failure of the core Mattermost workflow. Synthetic fixture output is
labeled fixture mode and is not real document extraction.

## Bursar Control Room domain boundary

This repository is being adapted into Bursar Control Room, a Switch-centered
procurement and invoice-review workflow. The new `app/bursar/` package is the
product-domain boundary for typed cases, evidence references, agent findings,
human decisions, append-only audit events, and simulated ledger entries.

Its deterministic decision service allowlists `approve`, `reject`,
`request_clarification`, and `override`. Agents can only produce findings;
only an identified finance reviewer can make a decision, rejection and
override require reasons, terminal cases cannot be decided again, and a
simulated ledger entry requires a recorded human approval or override first.

The existing AP workflow remains the reusable foundation during this staged
adaptation. Switch is the primary Bursar product surface: the Bursar Control
Room is a Switch-managed room bridged to Mattermost, and `bursar-reviewer` is
the named Switch agent in that room. The companion inspection UI is
intentionally read-only and secondary.

Verified live boundary: a human can post in the Bursar Control Room and
`bursar-reviewer` responds there under its invoice-review-only instructions.
The repository runtime can also post a typed task through the Switch agent
protocol. A complete clean-invoice flow has also been verified through the
Console-compatible Mattermost relay: intake, all five typed findings, human
approval, `human_decision_recorded`, and `ledger_result` were observed for a
fresh case in the Bursar Control Room. This relay path is explicitly a
Mattermost transport for the local Console bridge; it is not claimed as an
external client connection to the Console-managed agent.

Switch Console or its sidecar still owns the managed agent watcher and
connection. The repository's attempted external connection returned HTTP 410,
so no external client approval path is claimed. A standalone client would
require a separately registered agent with its own API key and connection; that
is not required for the verified Mattermost workflow used by this submission.
The separate Console-compatible relay flow above is verified. See
[DEMO.md](DEMO.md) for the exact boundaries.

### Security posture

Non-health API routes fail closed until bearer/API-key authentication is
configured. The explicit `BURSAR_API_AUTH_MODE=local` setting is reserved for
deliberate local development. Decision and ledger-related routes require a
server-derived finance-reviewer identity; caller-supplied actor fields are not
trusted. Uploads have bounded sizes and counts, accepted-type checks,
server-generated filenames, parser timeouts, and failure cleanup. SQLite uses
per-thread connections, transaction boundaries, WAL, and a busy timeout for
safe concurrent access.

Residual risks for this prototype are rate limiting, automated dependency
scans, idempotency keys for retryable POST requests, and the unavailable
external client connection to the Console-managed agent. Current standalone
Switch agent clients use WebSocket; SSE is legacy/deprecated compatibility
transport. Switch Console or its sidecar owns the managed watcher and
connection, and the attempted external connection returned HTTP 410. The
verified live inbound path is therefore the Console-compatible Mattermost
relay. An independent client would require a separately registered agent with
its own API key and connection, which is not required for this submission.

### Reproducible local scenarios

The local Bursar coordinator includes five deterministic fixtures:
`clean_invoice`, `duplicate_invoice`, `missing_evidence`,
`conflicting_evidence`, and `human_override`. Each reuses the typed invoice,
purchase-order, delivery-note, duplicate, and matching controls from the AP
foundation. Run all five with:

```bash
.venv/bin/python scripts/run_bursar_scenarios.py
```

Each case builds an evidence passport containing extracted fields, SHA-256
evidence references, check results, findings, decisions, audit events, and any
simulated ledger result. The in-memory timeline is append-only and can be
queried by case ID; events from another case are never included. A ledger
result is printed only for human approval or a reasoned human override.

### External Switch/Mattermost transport

The intended authentic live path is the documented Switch agent protocol. Current
standalone Switch agent clients use WebSocket; SSE is legacy/deprecated
compatibility transport. Switch Console or its sidecar owns the managed agent
watcher and connection. The repository retains a legacy compatibility client
that reports the attempted external connection's HTTP 410 safely; it does not
take over the Console-managed agent. The verified submission path is the
Console-compatible Mattermost relay, which does not require an independent
agent connection. The legacy `MattermostSwitchAdapter` remains available for
its provider contract, but it is not the Switch-connected demo path.

Configure the Switch-managed agent and existing Bursar room with:

```text
SWITCH_AGENT_BASE_URL=http://127.0.0.1:<agent-bridge-port>
SWITCH_AGENT_ID=<Switch-managed-agent-id>
SWITCH_AGENT_NAME=bursar-reviewer
SWITCH_AGENT_API_KEY=<Switch-agent-api-key>
SWITCH_ROOM_ID=<Bursar-Control-Room-id>
SWITCH_AGENT_TIMEOUT_SECONDS=10
```

These values are provisioned by Switch Console or the local agent controller;
never copy credential files into the repository. An independent client would
need a separately registered agent, its own API key, and its own connection;
that setup is not required for the verified Mattermost workflow. Run the real
room listener and post a synthetic review task with:

```bash
.venv/bin/python scripts/run_bursar_switch_runtime.py --post-demo-task --case-id switch-live-demo
```

The command posts a named `intake_agent` task through Switch, then attempts to
listen to the same room's Switch event stream. In Mattermost, a requester can
post a
structured message such as:

```text
/bursar intake {"case_id":"switch-live-demo","vendor_name":"Acme Supplies","invoice_number":"INV-SWITCH-001","total":"110.00","currency":"USD"}
```

If the configured agent bridge exposes inbound events, the Bursar runtime
posts typed findings and a decision request. A finance reviewer would then post
a structured approval such as
`approve switch-live-demo {"vendor_name":"Acme Supplies","invoice_number":"INV-SWITCH-001","total":"110.00","currency":"USD","reviewer_note":"Verified source invoice.","evidence_references":["invoice.pdf:p1"]}`.
Reject, clarification, and override remain human commands; approval and
override require the structured verification payload. Only the human event is
accepted as a decision; the app posts the recorded decision and simulated
ledger result back through Switch. Offline tests continue to use
`LocalFixtureSwitchAdapter`.

Current local verification for `bursar-reviewer` posts the task successfully,
then receives HTTP 410 because the attempted external client connection is
reserved for the Switch Console host. The runtime reports this explicitly and
does not take over the managed agent. Full external-client verification would
require a separately registered agent with its own API key and connection; that
is not required for the verified Mattermost workflow.

The `MattermostSwitchAdapter` is an optional HTTP transport behind the same
`SwitchAdapter` protocol. It uses the documented Mattermost REST v4 channel and
post endpoints; local tests and offline demos continue to use
`LocalFixtureSwitchAdapter`.

Configure a live room with environment variables (copy `.env.example` and
load it using your deployment's secret manager):

```text
SWITCH_BASE_URL=https://mattermost.example.com
SWITCH_TOKEN=<personal-access-token-or-bot-token>
SWITCH_TEAM_ID=<mattermost-team-id>
SWITCH_CHANNEL_ID=<existing-bursar-channel-id>
SWITCH_TIMEOUT_SECONDS=10
BURSAR_FINANCE_REVIEWER_IDS=<configured-mattermost-reviewer-user-id>
```

Live setup path: create a Mattermost bot or personal access token with access
to the Bursar team/channel, obtain the team and channel IDs from Mattermost,
set the variables above, then construct `MattermostSwitchAdapter` from
`SwitchConfiguration.from_env()`. If `SWITCH_CHANNEL_ID` is omitted, the
adapter uses the documented channel-create endpoint and resolves the returned
channel. No live credentials are required for the test suite. The adapter
does not connect the legacy graph or add model calls.

For the Console-compatible relay, `BURSAR_FINANCE_REVIEWER_IDS` is a
comma-separated server-side allowlist of Mattermost user IDs. The relay never
trusts an actor role supplied in a message; approval, rejection, clarification,
and override commands from other users are refused. API clients separately
use `BURSAR_API_AUTH_MODE=required`, `BURSAR_API_KEY`, and the finance-reviewer
API-key variables shown in `.env.example`.

The live API boundary exposes token-authenticated Mattermost transport only;
the obsolete username/password login fallback is not part of the active
application path. It exposes:

```text
POST /switch/messages   # typed invoice-intake message from the Bursar room
POST /switch/commands   # human command plus room_id and actor_id
```

Both routes validate the configured channel before invoking the deterministic
Bursar coordinator. The coordinator posts findings, the decision record, and
the simulated ledger result back through Mattermost. For a live synthetic demo
use `scripts/run_bursar_live_demo.py`; it fails clearly when live credentials
are absent and supports `--offline` for the local fixture transport:

```bash
.venv/bin/python scripts/run_bursar_live_demo.py --scenario clean_invoice
.venv/bin/python scripts/run_bursar_live_demo.py --offline --scenario duplicate_invoice
```

The explicit live smoke check is dry-run by default and never posts unless
`--send` is supplied:

```bash
.venv/bin/python scripts/run_bursar_switch_smoke.py
.venv/bin/python scripts/run_bursar_switch_smoke.py --send
```

## Bursar inspection dashboard

Start the read-only Bursar inspection surface:

```bash
.venv/bin/python -m streamlit run app/ui/bursar_dashboard.py
```

It displays deterministic local fixture cases, status chips, case details,
evidence passports, grouped findings, timelines, human decisions, and
simulated ledger results. It has no approval or mutation controls. Mattermost/
Switch remains the primary workflow surface for intake, collaboration, agent
findings, and human decisions. Read-only API projections are available at
`GET /bursar/cases`, `GET /bursar/cases/{case_id}`, and the case's
`/passport`, `/timeline`, `/findings`, `/decision`, and `/ledger` subroutes.

### SQLite persistence

The Bursar coordinator can persist cases, typed Switch messages, evidence,
findings, decisions, audit events, timeline events, passports, and simulated
ledger results in SQLite. Set either `BURSAR_DATABASE_PATH=data/bursar.db` or
`BURSAR_DATABASE_URL=sqlite:///absolute/path/to/bursar.db`. The schema is
created and migrated on startup. Remove the configured database file to reset
local state; do not put credentials, prompts, or secrets in it. If neither
variable is set, the coordinator remains in-memory for isolated offline tests.

Repository-level SQLite persistence is covered by automated tests. A controlled
live clean-invoice run using a temporary database outside the repository also
verified process-exit persistence: intake produced findings, a human approval
produced the decision and ledger result, and an independent post-exit query
found 1 audit event, 13 timeline events, and 1 ledger entry. No temporary
database or credentials are part of the repository.

### Docker Compose

Docker Compose runs the API and read-only inspection dashboard locally, sharing
the named `bursar_control_room_data` volume for SQLite:

```bash
cp .env.example .env  # optional; leave Switch/model values blank for offline mode
docker compose up --build
```

The API is available at `http://localhost:8000` and the dashboard at
`http://localhost:8501`. Switch/Mattermost remains external and is configured
only through runtime environment variables. Offline verification runs without
credentials:

```bash
docker compose run --rm api python scripts/run_bursar_scenarios.py
```

Stop with `docker compose down`. Reset only the SQLite volume with
`docker compose down -v`; this removes container data but never deletes source
files. Restart with `docker compose up --build`.

Docker runtime verification is environment-dependent. This checkout records
whether Docker is available; when it is unavailable, use the static Compose
test and do not treat that as a successful image build.

### Release verification

Run the final local submission check, security audit, and full suite with:

```bash
.venv/bin/python scripts/run_bursar_submission_verification.py
.venv/bin/python scripts/security_audit.py
.venv/bin/python -m pytest -q
```

The 90-second recording sequence is documented in
`docs/BURSAR_DEMO_RUNBOOK.md`.

### Safe extraction agent boundary

The optional `intake_extraction_agent` accepts only bounded invoice text and
case-scoped evidence locations. Its typed result contains extracted fields,
confidence, source locations, missing fields, uncertainty explanations, and a
reviewer summary. Model output is validated before it becomes a typed
`extraction_finding` message in the case room.

Configure the model provider with `MODEL_API_KEY`, `MODEL_BASE_URL`,
`MODEL_NAME`, and optional `MODEL_TIMEOUT_SECONDS`. The live boundary uses the
configured OpenAI-compatible JSON endpoint; missing model configuration fails
safely. Use `FixtureAgentProvider` through `--offline` for deterministic local
verification. Invoice text is explicitly marked untrusted in the prompt,
bounded in length, and never combined with unrelated room history.

The agent can extract, locate evidence, explain uncertainty, and summarize. It
cannot decide duplicates, policy, risk, approval, rejection, clarification, or
override, and it has no case-state or ledger mutation capability. Deterministic
services and the human decision gate remain authoritative.

## Features

- FastAPI service for run creation, lookup, approval, rejection, and audit lookup.
- LangGraph workflow with an approval interrupt and in-memory checkpointing.
- Strict Pydantic schemas for invoices, purchase orders, delivery notes, parsed
  documents, and audit records.
- Parser routing with LiteParse as the fast path and Docling for heavier parsing.
- Deterministic AP controls for validation, duplicate detection, 2-way / 3-way
  matching, exceptions, fraud, risk, GL coding, compliance, payment planning, and
  mock ERP posting.
- Streamlit review UI for local upload, run inspection, and audit report download.
- Real sample PDFs plus pytest coverage for the graph, services, API, parser
  contracts, schemas, and demo path.

## Quick Start

Prerequisites:

- Python 3.12+
- `uv`

Install and test:

```bash
uv sync
uv run pytest
```

Run the clean invoice demo:

```bash
uv run python scripts/run_demo.py \
  --invoice samples/invoice_001_canada_post_sample.pdf \
  --po samples/purchase_order_001_polychemtex.pdf \
  --delivery-note samples/delivery_note_001_bunker_receipt.pdf \
  --parser liteparse
```

Expected summary:

```text
final_status=completed
risk_level=low
erp_status=posted
```

Run an exception case:

```bash
uv run python scripts/run_demo.py \
  --invoice samples/invoice_002_tax_sample_local_supply.pdf
```

Expected summary:

```text
final_status=requires_approval
erp_status=not_posted
```

Write a markdown report:

```bash
uv run python scripts/run_demo.py \
  --invoice samples/invoice_001_canada_post_sample.pdf \
  --po samples/purchase_order_001_polychemtex.pdf \
  --delivery-note samples/delivery_note_001_bunker_receipt.pdf \
  --output-md data/processed/reports/latest-demo.md
```

## Legacy AP review UI

Start the local Streamlit review app:

```bash
uv run streamlit run app/ui/streamlit_app.py
```

The UI supports local document upload, graph execution, control inspection, and
markdown audit report download.

## API

Start the FastAPI service:

```bash
uv run invoice-to-pay-agent
```

The server listens on `http://localhost:8000`.

Available routes:

| Method | Route | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Health check |
| `POST` | `/runs` | Upload one or more files and start a run |
| `GET` | `/runs/{run_id}` | Fetch a run result |
| `POST` | `/runs/{run_id}/approve` | Resume an approval-gated run with authenticated reviewer verification |
| `POST` | `/runs/{run_id}/reject` | Resume an approval-gated run as rejected |
| `GET` | `/runs/{run_id}/audit` | Read audit events for a run |

Example upload:

```bash
curl -F "files=@samples/invoice_001_canada_post_sample.pdf" \
  -F "files=@samples/purchase_order_001_polychemtex.pdf" \
  -F "files=@samples/delivery_note_001_bunker_receipt.pdf" \
  http://localhost:8000/runs
```

Approval requires a JSON body containing corrected-or-confirmed `vendor_name`,
`invoice_number`, `total`, `currency`, `reviewer_note`, and at least one
`evidence_references` value. If a value differs from extraction,
`correction_reason` is also required. The reviewer identity is derived from the
authenticated finance-reviewer credential. Switch approvals use the same fields
as a JSON payload after the case ID.

## CLI

Main demo command:

```bash
uv run python scripts/run_demo.py --help
```

Current options:

```text
--invoice INVOICE
--po PO
--delivery-note DELIVERY_NOTE
--parser {liteparse,docling}
--output-md OUTPUT_MD
```

Approval helper scripts are available for local graph-resume experiments:

```bash
uv run python scripts/approve_demo.py --run-id <run_id>
uv run python scripts/reject_demo.py --run-id <run_id>
```

## Project Structure

```text
app/
  api/          FastAPI app and routes
  graph/        LangGraph state, workflow, and nodes
  schemas/      Pydantic data contracts
  services/     AP controls, parser routing, ERP mock, risk, matching, audit
  ui/           Streamlit review app
docs/           Demo report, launch notes, release notes
samples/        Sample invoice, PO, delivery, remittance, and reference PDFs
scripts/        CLI demo and approval helpers
tests/          Pytest suite
```

## Configuration

This project currently needs no external service credentials for the default
demo and test path.

Environment placeholders live in `.env.example` for future OpenAI and storage
settings. Keep dependency changes in `pyproject.toml` and `uv.lock`; add Python
packages with:

```bash
uv add <package>
```

## Testing

Run the full suite:

```bash
uv run pytest
```

Useful focused checks:

```bash
uv run pytest tests/test_graph.py
uv run pytest tests/test_api.py
uv run pytest tests/test_parser_router.py
uv run pytest tests/test_run_demo.py
```

## Sample Data

The `samples/` directory contains demo invoices, purchase orders, delivery
notes, statements, remittance advice, credit notes, and reference documents.

`samples/eval_manifest.jsonl` provides smoke-level scenario coverage for the
demo corpus.

## Current Limitations

- API workflow checkpoints are persisted to the configured SQLite checkpoint
  path (`BURSAR_CHECKPOINT_PATH`) and can resume interrupted approvals after a
  process restart; in-memory run metadata is only a response cache.
- ERPNext posting is implemented as a separately deployed adapter and validated
  against a disposable sandbox; production ERP deployment is not claimed.
- The review UI is local Streamlit, not a production approval portal.
- Parser behavior is suitable for prototype evaluation and tests, not certified
  financial document processing.
- Payment execution is represented as a control plan; this project does not move
  money.

## Documentation

- [Demo report](docs/demo-report.md)
- [Launch kit](docs/launch-kit.md)
- [Release notes](docs/release-v0.1.0.md)
- [Repository launch checklist](docs/repository-launch-checklist.md)
- [Contributing guide](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [Code of conduct](CODE_OF_CONDUCT.md)

## Contributing

Issues and pull requests are welcome. Before opening a PR:

```bash
uv sync
uv run pytest
```

Keep changes focused, update tests when behavior changes, and keep public docs
aligned with the actual command and API surface.

## License

MIT. See [LICENSE](LICENSE).
