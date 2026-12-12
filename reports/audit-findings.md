# V2 Audit Findings

## Confirmed findings

| Area | Evidence | Consequence |
|---|---|---|
| ERP | `app/services/erp_mock.py` imports `uuid4` and returns `ERP-{uuid4()}` with `status=posted`; `app/graph/nodes.py` creates `ERP-{run_id}`. | No external contract, no idempotency, and success is not supported by an accounting system response. |
| Workflow | `LocalBursarWorkflowCoordinator.__init__` defaults to `LocalFixtureSwitchAdapter`; `run_scenario` and tests rely on fixture checks. | Process-local fixture execution can be mistaken for durable workflow execution. |
| Extraction | `extract_invoice_stub` hardcodes `UNKNOWN_VENDOR`, EUR, zero subtotal/tax, and empty line items; `extract_text` rejects PDFs. | No functional document intelligence or field-level evidence. |
| Persistence | SQLite repository exists, but case transitions, decision uniqueness, idempotency, outbox/replay, and recovery state are incomplete. | Restart recovery does not prove exactly-once financial side effects. |
| Surface area | Many service modules are planning/readiness wrappers and multiple “mock”, “fixture”, and “simulated” paths coexist. | Broad claims exceed equivalent implementation depth. |

## Additional weaknesses to address

- Financial amount validation is distributed across graph nodes and fixtures rather than a single Decimal authority.
- Audit events are append-only by convention but lack a tamper-evident hash chain.
- Human decision persistence does not enforce one terminal decision at the database boundary.
- No durable idempotency key or outbox record protects retried accounting calls.
- No representative extraction evaluation report exists with precision/recall/F1 and latency methodology.
- UI is intentionally read-only fixture inspection and must not present synthetic values as operational metrics.
