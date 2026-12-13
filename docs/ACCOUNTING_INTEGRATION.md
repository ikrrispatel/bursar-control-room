# Accounting integration boundary

`app/accounting/erpnext.py` is a separately deployed ERPNext adapter. It
validates balanced Decimal posting requests, uses a restricted idempotency key,
serializes first-post attempts per key, retries transient transport failures,
and reconciles external GL Entry debit and credit totals. The adapter returns
the external Journal Entry identifier and distinguishes `posted` from
`already_posted`.

The repository also retains `LocalAccountingSandbox` for deterministic tests.
Neither the sandbox nor the ERPNext fixture tests represent a university
financial system or a production deployment. The recorded ERPNext evidence is
from a disposable sandbox and contains no production credentials.
