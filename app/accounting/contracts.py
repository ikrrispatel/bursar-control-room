from __future__ import annotations

from decimal import Decimal
from enum import StrEnum
from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field


class AccountingErrorClass(StrEnum):
    VALIDATION = "validation"
    DUPLICATE = "duplicate"
    TRANSIENT = "transient"
    PERMANENT = "permanent"


class PostingRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    idempotency_key: str = Field(
        min_length=8, max_length=128, pattern=r"^[A-Za-z0-9][A-Za-z0-9._:-]*$"
    )
    invoice_number: str = Field(min_length=1)
    vendor: str = Field(min_length=1)
    amount: Decimal = Field(gt=0)
    currency: str = Field(min_length=3, max_length=3)


class PostingResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str
    transaction_id: str | None = None
    idempotency_key: str
    error_class: AccountingErrorClass | None = None
    message: str | None = None


class AccountingGateway(Protocol):
    def post_invoice(self, request: PostingRequest) -> PostingResponse: ...
