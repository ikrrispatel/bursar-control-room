from decimal import Decimal

import httpx
import pytest

from app.accounting.contracts import AccountingErrorClass, PostingRequest
from app.accounting.erpnext import ERPNextConfig, ERPNextError, ERPNextGateway


def config() -> ERPNextConfig:
    return ERPNextConfig(
        "https://erpnext.test",
        "key",
        "secret",
        "Bursar Sandbox",
        "Expense - BS",
        "Bank - BS",
        retry_attempts=2,
    )


def test_posts_balanced_journal_and_parses_external_identifier() -> None:
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.method == "GET":
            return httpx.Response(200, json={"data": []})
        if request.method == "PUT":
            return httpx.Response(200, json={"data": {"name": "ACC-JV-0001", "docstatus": 1}})
        return httpx.Response(200, json={"data": {"name": "ACC-JV-0001"}})

    gateway = ERPNextGateway(
        config(),
        httpx.Client(
            transport=httpx.MockTransport(handler), base_url="https://erpnext.test"
        ),
    )
    result = gateway.post_invoice(
        PostingRequest(
            idempotency_key="case-12345",
            invoice_number="INV-1",
            vendor="Acme",
            amount=Decimal("10.00"),
            currency="USD",
        )
    )
    assert result.transaction_id == "ACC-JV-0001"
    assert len(requests) == 3
    assert b"case-12345" in requests[1].content
    assert b"10.00" in requests[1].content
    assert requests[2].method == "PUT"


def test_existing_external_identifier_is_idempotent() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"data": [{"name": "ACC-JV-0001"}]})

    gateway = ERPNextGateway(
        config(),
        httpx.Client(
            transport=httpx.MockTransport(handler), base_url="https://erpnext.test"
        ),
    )
    result = gateway.post_invoice(
        PostingRequest(
            idempotency_key="case-12345",
            invoice_number="INV-1",
            vendor="Acme",
            amount=Decimal("10.00"),
            currency="USD",
        )
    )
    assert result.status == "already_posted"
    assert result.transaction_id == "ACC-JV-0001"


def test_authentication_failure_is_permanent() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"exc": "unauthorized"})

    gateway = ERPNextGateway(
        config(),
        httpx.Client(
            transport=httpx.MockTransport(handler), base_url="https://erpnext.test"
        ),
    )
    with pytest.raises(ERPNextError) as error:
        gateway.post_invoice(
            PostingRequest(
                idempotency_key="case-12345",
                invoice_number="INV-1",
                vendor="Acme",
                amount=Decimal("10.00"),
                currency="USD",
            )
        )
    assert error.value.error_class == AccountingErrorClass.PERMANENT


def test_ledger_reconciliation_requires_balanced_external_rows() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, json={"data": [{"debit": 10, "credit": 0}, {"debit": 0, "credit": 10}]}
        )

    gateway = ERPNextGateway(
        config(),
        httpx.Client(
            transport=httpx.MockTransport(handler), base_url="https://erpnext.test"
        ),
    )
    assert gateway.reconcile_ledger("ACC-JV-0001", Decimal(10)) is True


def test_retryable_external_failure_is_retried() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(503, json={"error": "temporary"})
        if request.method == "GET":
            return httpx.Response(200, json={"data": []})
        if request.method == "PUT":
            return httpx.Response(200, json={"data": {"name": "ACC-JV-0002", "docstatus": 1}})
        return httpx.Response(200, json={"data": {"name": "ACC-JV-0002"}})

    gateway = ERPNextGateway(
        config(),
        httpx.Client(
            transport=httpx.MockTransport(handler), base_url="https://erpnext.test"
        ),
    )
    result = gateway.post_invoice(
        PostingRequest(
            idempotency_key="case-12345",
            invoice_number="INV-1",
            vendor="Acme",
            amount=Decimal("10.00"),
            currency="USD",
        )
    )
    assert result.transaction_id == "ACC-JV-0002"
    assert calls == 4
