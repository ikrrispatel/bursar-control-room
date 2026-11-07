# Launch Kit

## Repository Metadata

Description:

```text
Switch-centered, human-gated invoice review for procurement teams.
```

Website:

```text
https://github.com/ikrrispatel/bursar-control-room
```

Topics:

```text
switch
ai-agents
invoice-processing
accounts-payable
human-in-the-loop
mattermost
procurement
auditability
```

## Issues To Open

1. `good first issue: add Streamlit review UI polish`
2. `good first issue: add README architecture diagram refinements`
3. `good first issue: add PostgreSQL persistence for runs`
4. `good first issue: add MinIO document archive`
5. `good first issue: add CSV export for ERP posting payload`
6. `good first issue: add sample invoice eval case`
7. `help wanted: add QuickBooks mock connector`
8. `help wanted: add NetSuite vendor bill draft adapter`

Use the `good first issue` label for 1-6 and `help wanted` for 7-8.

## Warm DM

```text
Hey — I built Bursar Control Room, a Switch-centered invoice review workflow.

The AI investigates extraction, duplicates, evidence, matching, and risk in a shared room. A finance reviewer owns the decision, and the simulated ledger stays locked until approval.

Would love your blunt feedback:
https://github.com/ikrrispatel/bursar-control-room
```

## LinkedIn Launch

```text
Most invoice AI demos stop at OCR.

But AP teams do not lose most time extracting text.
They lose it on missing POs, duplicate invoices, vendor mismatches, GL coding, approval chasing, payment holds, and audit reconstruction.

So I built Bursar Control Room: a Switch-connected, typed invoice-review workflow with a human decision gate.

It handles:
- parser routing
- invoice / PO / delivery matching
- duplicate checks
- exception classification
- fraud controls
- approval routing
- ERP mock posting
- audit logs
- eval scenarios

Repo:
https://github.com/ikrrispatel/bursar-control-room

I am looking for feedback from finance automation builders, AP people, ERP consultants, and AI engineers.
```

## Hacker News

Title:

```text
Show HN: Invoice-to-Pay Agent - LangGraph workflow for AP automation
```

Body:

```text
I built a small open-source prototype for invoice-to-pay automation.

Most invoice demos stop at OCR. This one models the AP workflow after extraction: PO/receipt matching, duplicate checks, fraud controls, approval routing, payment holds, ERP mock posting, and audit logs.

It is built with FastAPI, LangGraph, Pydantic v2, parser routing, pytest scenarios, and sample PDFs.

I would love feedback from people who have worked with AP, ERP integrations, document AI, or finance automation.
```

## Reddit Feedback Post

```text
I built an open-source AP automation prototype and want feedback from people who process invoices.

It is not a product pitch. I am trying to understand whether the workflow logic matches real AP pain:
- PO matching
- duplicate checks
- approval routing
- payment holds
- vendor mismatch
- ERP handoff
- audit log

What am I missing?
```
