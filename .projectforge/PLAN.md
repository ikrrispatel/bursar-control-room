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
- [x] Extraction and financial domain kernel.
- [x] Durable workflow/idempotency/recovery kernel.
- [x] Local accounting contract and reconciliation.
- [x] External ERPNext adapter, sandbox post, idempotency, submission, and GL reconciliation.
- [x] Security/dependency audit and historical-secret investigation.
- [x] Representative licensed-document evaluation and reliability benchmarks.
- [x] UI browser evidence and independent financial/security/performance review.
- [x] Multilingual parser remediation, held-out evaluation split, and tool-selection evidence.
- [ ] Credential-owner rotation evidence and user approval of the proposed supported-scope decision.
- [x] Human-verification enforcement, fail-closed posting tests, final scope documentation, dashboard disclosure, and repository-description proposal (no publication).
