# Security Remediation Evidence

## Dependency advisories

Initial Trivy scan reported 169 findings across 16 resolved packages. The lockfile was upgraded with `uv lock --upgrade`, installed with `uv sync --locked`, and regression-tested. A second `trivy fs --scanners vuln` scan reports **0 advisories**. The only residual package branch was `soupsieve 2.10` for Python `<3.11.5`; the project now declares `requires-python = ">=3.11.5"`, matching the supported CI/runtime baseline, and the lockfile contains only `soupsieve 4.1.5`.

Compatibility evidence: `./.venv/bin/pytest -q` → 359 passed; ERPNext adapter focused tests → 5 passed.

## Historical secret review

- Scanned all 36 reachable Git commits affecting `.env.example` without printing secret values.
- One non-placeholder `SWITCH_PASSWORD` value was found in commit `f2035128ce778467a518d805734dbd8c0c5eab19`; its value is intentionally withheld.
- The affected template key is a Mattermost/Switch password-login fallback, not an ERPNext credential. The surrounding history identifies its purpose as the legacy Mattermost REST login path (`SWITCH_USERNAME` + `SWITCH_PASSWORD`); the template's provider URL remains a placeholder, so the exact deployment instance cannot be determined from Git alone.
- The candidate was introduced by the `Change SWITCH_PASSWORD in .env.example` commit and removed from the current template by `Remove credential from environment template`; descendants preserve the introducing commit in history. The value may be a generated fixture, but its 32-character non-placeholder form cannot be proven benign from the repository.
- The current tracked template no longer contains the historical password
  setting. The obsolete username/password Mattermost fallback has been removed
  from active configuration and transport code; the relay accepts only a
  provider-issued `SWITCH_TOKEN`, and the `/api/v4/users/login` path is not
  called by the application.
- Because history is preserved and no credential owner/secret manager is available in this workspace, rotation is not performed autonomously. If the value was ever used, revoke/rotate it in the Mattermost/Switch provider and replace the affected secret-manager entry. History rewriting remains a separate user-approved operation.
- No real university financial-system credentials were accessed or tested.

## Required owner remediation

Treat the candidate as compromised unless the credential owner can prove it was
never used. The appropriate administrator is the Mattermost system
administrator or workspace owner responsible for the deployment associated
with `SWITCH_BASE_URL`; the repository cannot identify a named administrator
from preserved history. From that Mattermost instance:

1. Identify the Mattermost user or bot account historically associated with the
   deployment's Switch relay.
2. Revoke the account's active sessions and personal access tokens in the
   Mattermost administration/security console. If the historical value was a
   password, reset that account password as well.
3. Issue a replacement bot/personal-access token and update only the deployment
   secret store's `SWITCH_TOKEN`; do not paste any value into Git, chat, or logs.
4. Restart the relay and run the authenticated Mattermost smoke test with the
   replacement token. Record only the revocation/rotation date, administrator,
   and provider—not the credential.

Do not rewrite history or force-push as part of this remediation without separate
explicit approval. A history rewrite would be a subsequent repository operation,
not a substitute for provider-side revocation.

## Current status

Dependency remediation is complete. Historical exposure is contained in the working tree but remains a publication blocker until the credential owner confirms revocation/rotation or approves a documented release exception.
