from decimal import Decimal

from app.accounting.contracts import PostingRequest
from app.accounting.sandbox import LocalAccountingSandbox


def test_local_accounting_contract_is_idempotent() -> None:
    gateway = LocalAccountingSandbox()
    request = PostingRequest(
        idempotency_key="case-12345",
        invoice_number="INV-1",
        vendor="Acme",
        amount=Decimal("12.00"),
        currency="USD",
    )
    first = gateway.post_invoice(request)
    second = gateway.post_invoice(request)
    assert first.status == "posted"
    assert second.status == "already_posted"
    assert second.transaction_id == first.transaction_id
