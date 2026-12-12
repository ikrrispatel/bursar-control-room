from __future__ import annotations

from uuid import NAMESPACE_URL, uuid5

from app.accounting.contracts import (
    AccountingErrorClass,
    AccountingGateway,
    PostingRequest,
    PostingResponse,
)


class LocalAccountingSandbox(AccountingGateway):
    """Deterministic local accounting contract; not a production ERP."""

    def __init__(self) -> None:
        self._postings: dict[str, PostingResponse] = {}

    def post_invoice(self, request: PostingRequest) -> PostingResponse:
        if request.currency != request.currency.upper():
            return PostingResponse(
                status="rejected",
                idempotency_key=request.idempotency_key,
                error_class=AccountingErrorClass.VALIDATION,
                message="currency must be uppercase",
            )
        previous = self._postings.get(request.idempotency_key)
        if previous is not None:
            return previous.model_copy(update={"status": "already_posted"})
        transaction_id = f"sandbox-{uuid5(NAMESPACE_URL, request.idempotency_key)}"
        response = PostingResponse(
            status="posted",
            transaction_id=transaction_id,
            idempotency_key=request.idempotency_key,
        )
        self._postings[request.idempotency_key] = response
        return response
