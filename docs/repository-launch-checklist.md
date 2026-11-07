# Repository Launch Checklist

Use this before sharing the project on LinkedIn, Hacker News, Reddit, or with AP/ERP reviewers.

## GitHub Profile

- Add repository description: `Switch-centered, human-gated invoice review for procurement teams.`
- Add topics: `switch`, `ai-agents`, `invoice-processing`, `accounts-payable`, `human-in-the-loop`, `mattermost`, `procurement`, `auditability`.
- Confirm the root `LICENSE` file is present.
- Link the verified 46-second demo: `https://youtu.be/zcZrPnxpJew`.
- Link [docs/demo-report.md](demo-report.md) from any launch post.

## Launch Message

Lead with the workflow pain:

```text
I built Bursar Control Room, a Switch-centered invoice review workflow.

Not another "send PDF to LLM" demo.

The painful part of accounts payable is usually not extraction.
It is missing PO support, duplicate invoice risk, vendor/payment mismatches,
approval chasing, unclear GL coding, payment holds, and audit reconstruction.
```

Ask for feedback, not stars:

```text
For AP managers, controllers, NetSuite/SAP/Dynamics consultants, and finance automation builders:
what is the AP exception that still wastes the most time in real companies?
```

## Demo Assets

- Live clean path: Switch/Mattermost intake, named `bursar-reviewer` findings, authorized approval, and simulated ledger result.
- Offline exception path: duplicate blocking, missing-evidence clarification, conflicting-evidence escalation, and reasoned override.
- Technical proof: typed findings, deterministic policy controls, human-only decisions, evidence passport, audit timeline, and pytest scenarios.

## Good First Issues

- Build a review UI that shows run status, PO/delivery match, duplicate risk, approval route, payment status, and audit events.
- Add persisted API run storage behind the current in-memory `RUNS` map.
- Wire real LiteParse/Docling extraction through graph execution instead of deterministic parser fixtures.
- Add ERP connector contracts for NetSuite, SAP, Dynamics, Exact, and Odoo without moving money.
