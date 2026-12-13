# Decisions

## 2026-12-12 — V2 modernization direction

- Preserve the existing Bursar identity, Switch/Mattermost adapter boundary, MIT repository license, and Git history.
- Keep `LocalFixtureSwitchAdapter` as an explicitly labeled offline test adapter; remove it as the implicit production coordinator default.
- Prefer a durable SQLite implementation first because it is already present, testable locally, and avoids introducing an unverified distributed framework. Expose repository interfaces so PostgreSQL or Temporal can be evaluated later.
- Use deterministic extraction/validation as the authority. Model-assisted extraction remains optional and cannot approve financial correctness.
- Use ERPNext/Odoo only as a separately deployed contract reference; do not embed copyleft source. Implement a local accounting sandbox contract for reproducible tests when external services are unavailable.
- Use Docling/LiteParse capabilities already locked in the project; record their licenses and avoid copying source.

## 2026-12-12 — Final release hardening

- Require structured JSON verification for Switch approvals and overrides. The
  authenticated finance-reviewer identity is authoritative; request-supplied
  reviewer IDs are ignored.
- Permit corrected financial fields only with a correction reason and evidence
  references. Preserve original and corrected values in an audit event before
  simulated or external accounting effects.
- Use the compatible SQLite LangGraph checkpointer for API runs. Keep
  `InMemorySaver` as the explicit default for isolated unit tests.
- Chain and serialize JSONL audit writes, migrating legacy unchained local audit
  records on first append while preserving their event content.
- Serialize ERPNext first-post attempts by idempotency key and constrain keys to
  the documented safe character set.
