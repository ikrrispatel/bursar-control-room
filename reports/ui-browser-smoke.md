# UI Browser Smoke Evidence

Command: `./.venv/bin/streamlit run app/ui/bursar_dashboard.py --server.headless true --server.port 18501`

A browser opened the rendered dashboard and verified the following visible states:

- `Bursar Control Room` loads without a runtime error.
- The sidebar explicitly says `Fixture mode only` and `deterministic synthetic cases`.
- The case selector is labeled `Synthetic case`.
- The workflow stage is explicitly labeled `Simulated ledger`.
- The page identifies itself as a `Read-only inspection surface`.
- Persisted fixture evidence, timeline events, decision state, and ledger state render together.

This is a functional render smoke test, not evidence that fixture data is live accounting data.
