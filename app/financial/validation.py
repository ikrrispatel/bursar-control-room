from __future__ import annotations

import hashlib
from collections.abc import Iterable
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CENT = Decimal("0.01")


class FinancialValidationError(ValueError):
    """A deterministic financial invariant failed."""


def money(value: str | float | Decimal) -> Decimal:
    try:
        amount = Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError) as exc:
        raise FinancialValidationError(f"invalid monetary amount: {value!r}") from exc
    if not amount.is_finite() or amount < 0:
        raise FinancialValidationError(
            "monetary amount must be finite and non-negative"
        )
    return amount


def reconcile_amounts(
    subtotal: Decimal, tax: Decimal, total: Decimal, *, tolerance: Decimal = CENT
) -> None:
    subtotal, tax, total = money(subtotal), money(tax), money(total)
    if abs(subtotal + tax - total) > tolerance:
        raise FinancialValidationError(
            f"subtotal plus tax does not reconcile to total: {subtotal} + {tax} != {total}"
        )


def reconcile_line_items(
    line_totals: Iterable[Decimal], subtotal: Decimal, *, tolerance: Decimal = CENT
) -> None:
    expected = sum((money(value) for value in line_totals), Decimal("0.00"))
    if abs(expected - money(subtotal)) > tolerance:
        raise FinancialValidationError(
            f"line items do not reconcile to subtotal: {expected} != {subtotal}"
        )


def invoice_fingerprint(
    vendor: str, invoice_number: str, total: Decimal, currency: str
) -> str:
    normalized = "|".join(
        (
            vendor.strip().casefold(),
            invoice_number.strip().casefold(),
            str(money(total)),
            currency.strip().upper(),
        )
    )
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()
