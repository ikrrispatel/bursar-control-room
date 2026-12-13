from __future__ import annotations

import json
import threading
import time
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any, ClassVar

import httpx

from app.accounting.contracts import (
    AccountingErrorClass,
    PostingRequest,
    PostingResponse,
)


class ERPNextError(RuntimeError):
    """An ERPNext contract or transport failure."""

    def __init__(self, message: str, error_class: AccountingErrorClass) -> None:
        super().__init__(message)
        self.error_class = error_class


@dataclass(frozen=True)
class ERPNextConfig:
    base_url: str
    api_key: str
    api_secret: str
    company: str
    debit_account: str
    credit_account: str
    timeout_seconds: float = 10.0
    retry_attempts: int = 3


class ERPNextGateway:
    """HTTP adapter for a separately deployed ERPNext sandbox.

    It posts a balanced Journal Entry and uses the idempotency key as a stable
    external reference. ERPNext is never bundled or treated as a local mock.
    """

    def __init__(
        self, config: ERPNextConfig, client: httpx.Client | None = None
    ) -> None:
        self.config = config
        self._client = client or httpx.Client(
            base_url=config.base_url.rstrip("/"),
            headers={"Authorization": f"token {config.api_key}:{config.api_secret}"},
            timeout=config.timeout_seconds,
        )

    def close(self) -> None:
        self._client.close()

    def post_invoice(self, request: PostingRequest) -> PostingResponse:
        with self._post_lock(request.idempotency_key):
            existing = self._find_existing(request.idempotency_key)
            if existing is not None:
                return existing
            payload = {
                "doctype": "Journal Entry",
                "company": self.config.company,
                "posting_date": date.today().isoformat(),
                "user_remark": f"Bursar idempotency key: {request.idempotency_key}",
                "accounts": [
                    {
                        "account": self.config.debit_account,
                        "debit_in_account_currency": str(request.amount),
                        "credit_in_account_currency": "0",
                    },
                    {
                        "account": self.config.credit_account,
                        "debit_in_account_currency": "0",
                        "credit_in_account_currency": str(request.amount),
                    },
                ],
            }
            response = self._request(
                "POST", "/api/resource/Journal Entry", json={"data": payload}
            )
            data = response.get("data") if isinstance(response, dict) else None
            transaction_id = data.get("name") if isinstance(data, dict) else None
            if not transaction_id:
                raise ERPNextError(
                    "ERPNext response did not contain a Journal Entry name",
                    AccountingErrorClass.PERMANENT,
                )
            self._request(
                "PUT",
                f"/api/resource/Journal Entry/{transaction_id}",
                json={"data": {"docstatus": 1}},
            )
            return PostingResponse(
                status="posted",
                transaction_id=str(transaction_id),
                idempotency_key=request.idempotency_key,
            )

    _locks: ClassVar[dict[str, threading.Lock]] = {}
    _locks_guard: ClassVar[threading.Lock] = threading.Lock()

    @classmethod
    def _post_lock(cls, key: str) -> threading.Lock:
        with cls._locks_guard:
            return cls._locks.setdefault(key, threading.Lock())

    def reconcile_ledger(self, transaction_id: str, expected_amount: Decimal) -> bool:
        response = self._request(
            "GET",
            "/api/resource/GL Entry",
            params={
                "filters": json.dumps([["voucher_no", "=", transaction_id]]),
                "fields": '["debit","credit"]',
            },
        )
        rows = response.get("data", []) if isinstance(response, dict) else []
        debit = sum((Decimal(str(row.get("debit", 0))) for row in rows), Decimal(0))
        credit = sum((Decimal(str(row.get("credit", 0))) for row in rows), Decimal(0))
        return (
            debit == expected_amount and credit == expected_amount and debit == credit
        )

    def _find_existing(self, idempotency_key: str) -> PostingResponse | None:
        response = self._request(
            "GET",
            "/api/resource/Journal Entry",
            params={
                "filters": json.dumps(
                    [["user_remark", "=", f"Bursar idempotency key: {idempotency_key}"]]
                ),
                "limit_page_length": 1,
            },
        )
        rows = response.get("data", []) if isinstance(response, dict) else []
        if not rows:
            return None
        transaction_id = rows[0].get("name")
        if not transaction_id:
            raise ERPNextError(
                "ERPNext idempotency lookup returned an invalid row",
                AccountingErrorClass.PERMANENT,
            )
        return PostingResponse(
            status="already_posted",
            transaction_id=str(transaction_id),
            idempotency_key=idempotency_key,
        )

    def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        last_error: ERPNextError | None = None
        for attempt in range(self.config.retry_attempts):
            try:
                response = self._client.request(method, path, **kwargs)
            except httpx.TimeoutException:
                last_error = ERPNextError(
                    "ERPNext request timed out", AccountingErrorClass.TRANSIENT
                )
            except httpx.HTTPError:
                last_error = ERPNextError(
                    "ERPNext transport failed", AccountingErrorClass.TRANSIENT
                )
            else:
                if response.status_code in {408, 429} or response.status_code >= 500:
                    last_error = ERPNextError(
                        "ERPNext returned a retryable error",
                        AccountingErrorClass.TRANSIENT,
                    )
                elif response.status_code in {401, 403}:
                    raise ERPNextError(
                        "ERPNext authentication failed", AccountingErrorClass.PERMANENT
                    )
                elif response.status_code >= 400:
                    raise ERPNextError(
                        "ERPNext rejected the accounting request",
                        AccountingErrorClass.VALIDATION,
                    )
                else:
                    try:
                        return response.json()
                    except ValueError as exc:
                        raise ERPNextError(
                            "ERPNext returned invalid JSON",
                            AccountingErrorClass.PERMANENT,
                        ) from exc
            if attempt + 1 < self.config.retry_attempts:
                time.sleep(min(0.25 * (2**attempt), 1.0))
        raise last_error or ERPNextError(
            "ERPNext request failed", AccountingErrorClass.TRANSIENT
        )
