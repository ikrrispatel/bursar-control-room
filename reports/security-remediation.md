# Security Remediation Evidence

## Dependency advisories

Initial Trivy scan reported 169 findings across 16 resolved packages. The lockfile was upgraded with `uv lock --upgrade`, installed with `uv sync --locked`, and regression-tested. A second `trivy fs --scanners vuln` scan reports **0 advisories**. The only residual package branch was `soupsieve 2.10` for Python `<3.11.5`; the project now declares `requires-python = ">=3.11.5"`, matching the supported CI/runtime baseline, and the lockfile contains only `soupsieve 4.1.5`.

Compatibility evidence: `./.venv/bin/pytest -q` → 359 passed; ERPNext adapter focused tests → 5 passed.

## Historical secret review

- Scanned all 36 reachable Git commits affecting `.env.example` without printing secret values.
- One non-placeholder `SWITCH_PASSWORD` value was found in commit `f2035128ce778467a518d805734dbd8c0c5eab19`; its value is intentionally withheld.
- The current tracked template uses `replace-with-local-password`; current source scans pass.
- Because history is preserved and no credential owner/secret manager is available in this workspace, rotation is not performed autonomously. If the value was ever used, revoke/rotate it in the Mattermost/Switch provider and replace the affected secret-manager entry. History rewriting remains a separate user-approved operation.
- No real university financial-system credentials were accessed or tested.

## Current status

Dependency remediation is complete. Historical exposure is contained in the working tree but remains a publication blocker until the credential owner confirms revocation/rotation or approves a documented release exception.
