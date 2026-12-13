# Proposed release scope

Bursar Control Room is an auditable financial workflow and reconciliation
platform. Document extraction is assistive: it produces candidates and evidence
for a finance reviewer. It is not an autonomous financial decision engine.

## Included

- Durable case transitions, interruption recovery, duplicate protection, and
  append-only/tamper-evident audit evidence.
- Decimal-based financial validation, reconciliation, and idempotent accounting
  requests.
- A separately deployed ERPNext sandbox adapter with external identifiers and
  reconciliation evidence.
- A mandatory posting boundary requiring an identified approval plus explicit
  reviewer values for vendor, invoice number, total, currency, and a note.
- Controlled corrections: original and corrected values, correction reason,
  evidence references, authenticated reviewer identity, and UTC audit time are
  retained before a corrected request can post.
- A read-only dashboard whose fixture data and simulated ledger are labeled as
  such.

## Explicitly excluded

- Autonomous posting based on parser confidence, low risk, or an agent finding.
- A general-purpose multilingual OCR product or a production accuracy claim.
- Access to real university financial systems or production ERP credentials.
- Publication before historical credential remediation and user approval.

## Original objectives not met

The original held-out targets of core-field F1 ≥ 0.85, vendor accuracy ≥ 90%,
and total-amount accuracy ≥ 95% were not achieved. The actual results remain in
[`reports/public-eval-heldout-100.json`](../reports/public-eval-heldout-100.json)
and the methodology review. They are not hidden, reweighted, or presented as
production capability.

## Approved narrower release specification

Release only as a local/reference workflow-control implementation for
human-verified invoice cases. Supported documents must provide all four
critical fields in a reviewable form; uncertain, missing, or inconsistent
extraction is routed to review and cannot trigger accounting. Evaluation claims
are limited to the measured corpus and the reported assisted-extraction
behavior. ERPNext evidence is sandbox-only.

This approved narrowing is a scope decision, not a falsification or deletion of
the original objectives. The strict ProjectForge gate remains blocked by the
historical credential until the owner rotates or formally assesses it, and
publication remains blocked by that security finding.
