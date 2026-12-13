# Independent Final Review

Review basis: source inspection, focused regression tests, the disposable
ERPNext transaction, the 100-document development run, the separate 100-document
held-out run, the SQLite reliability benchmark, security scans, and the strict
ProjectForge gate.

## Findings and disposition

| Area | Finding | Priority | Disposition |
|---|---|---:|---|
| Financial correctness | Decimal arithmetic, balanced posting, reconciliation, and mismatch rejection are covered by focused tests. | — | Resolved; retained. |
| Multilingual extraction | English-only labels and money parsing caused the original F1 0.20. Portuguese labels, comma decimals, dates, identifiers, vendor layout, and localized rows were added with regression tests. | High | Improved, but held-out targets remain unmet; supported scope remains explicitly limited. |
| Evaluation methodology | Original evaluation used one slice and exact strings, conflating OCR substitutions with field semantics. | High | Resolved by separate development/held-out ranges, accent/punctuation normalization, identifier normalization, fuzzy vendor comparison threshold, latency, failure cases, and explicit limitations. |
| ERPNext | Create-only posting would not produce GL rows; the adapter now submits the Journal Entry before reconciliation. | High | Resolved and verified with external ID `ACC-JV-2026-00003`. |
| Idempotency | Repeated external requests resolve the stable `user_remark` to the same ERPNext identifier. | Medium | Resolved with per-key serialization in the adapter, safe idempotency-key validation, and structured ERPNext filters; provider-side uniqueness remains an operational defense-in-depth recommendation. |
| Workflow persistence | SQLite recovery, replay, duplicate effects, unauthorized approvals, and audit tamper tests remain green. | — | Resolved for the documented SQLite scope; API LangGraph checkpoints are now persisted with `langgraph-checkpoint-sqlite`. |
| Switch approval boundary | Earlier room approvals could create a ledger without structured field verification. | High | Resolved: approval/override commands require JSON verification, correction reason/evidence when needed, and authenticated reviewer identity. |
| Audit persistence | Earlier JSONL writes were unlocked and unchained. | High | Resolved: per-path serialization, hash chaining, legacy local-record migration, and chain verification are implemented and tested. |
| Security | A non-placeholder historical `SWITCH_PASSWORD` candidate remains in preserved history. | Critical | Not bypassed; credential owner must rotate/revoke it. No value was printed or used. |
| Reproducibility | PaddleOCR was experimentally installed only in `/tmp`; it did not return within the bounded ARM64 inference test. | Medium | Rejected as a runtime dependency; experiment and rationale are recorded. |

## Review conclusion

No critical financial, persistence, audit, or dependency defects remain in the
checked-in implementation. Release is still not publication-ready because the
historical credential requires owner action and the measured held-out extraction
results do not meet the requested portfolio targets.

The final held-out slice measured invoice-number F1 **0.429**, vendor document
accuracy **0.57**, total F1 **0.485**, document required-field accuracy **0.02**,
OCR failure rate **0**, mean latency **0.695 s**, and p95 latency **0.974 s**.
The development slice measured total F1 **0.625** and vendor document accuracy
**0.53**. These are reported as-is; no held-out examples were removed.
