# Bursar Control Room V2 Plan

## Classification

- Domain: backend engineering, distributed systems, document intelligence, cybersecurity.
- Complexity: flagship.
- Portfolio delta: durable workflow execution, financial correctness, and replayable evidence; closest overlap is the existing Bursar document workflow and `prediction-market-research-terminal`'s reproducible evaluation discipline.
- Non-goals: access to university systems, fabricated ERP success, production-readiness claims from local benchmarks, or public GitHub publication.

## Acceptance evidence

1. Audit findings and additional weaknesses are recorded with source evidence.
2. PDF/text extraction produces structured fields, line items, provenance, confidence, reconciliation, and review-required status; unknown fields are not silently defaulted.
3. Durable case transitions are persisted transactionally, idempotent, replayable, and recoverable after interruption without duplicate ledger operations.
4. Accounting integration has a local verifiable contract, validated requests, parsed responses, idempotency, error classification, and explicit sandbox boundary.
5. Financial invariants cover Decimal precision, tax/subtotal reconciliation, duplicates, PO matching, approvals, and ledger balance.
6. Security controls cover authorization, upload validation, redaction, prompt-injection-resistant document handling, and tamper-evident audit chaining.
7. Representative tests cover unit, integration, property, concurrency, recovery, security, and end-to-end behavior.
8. Benchmarks measure representative workloads and report methodology, environment, and limitations.
9. UI values originate from persisted application state and browser tests cover core states.
10. README, architecture, threat model, runbook, claim ledger, references, status, and quality manifest are current.

## Execution order

- [x] Baseline checkout, dependency lock verification, onboarding, and 347-test baseline.
- [x] Audit source evidence and reference/license research.
- [ ] Extraction and financial domain kernel.
- [ ] Durable workflow/idempotency/recovery kernel.
- [ ] Local accounting contract and reconciliation.
- [ ] Security/audit hardening.
- [ ] UI and operational evidence.
- [ ] Adversarial, concurrency, benchmark, and independent review.
- [ ] Documentation, quality gate, and profile-sync review artifact (no publication).
