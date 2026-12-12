from decimal import Decimal

import pytest

from app.financial.validation import (
    FinancialValidationError,
    invoice_fingerprint,
    money,
    reconcile_amounts,
    reconcile_line_items,
)


def test_money_is_decimal_and_rounds_half_up() -> None:
    assert money("10.005") == Decimal("10.01")


def test_reconcile_amounts_rejects_mismatch() -> None:
    with pytest.raises(FinancialValidationError, match="does not reconcile"):
        reconcile_amounts(Decimal(10), Decimal(1), Decimal(12))


def test_reconcile_line_items_accepts_cent_tolerance() -> None:
    reconcile_line_items([Decimal("1.00"), Decimal("2.00")], Decimal("3.01"))


def test_invoice_fingerprint_is_stable_and_normalized() -> None:
    assert invoice_fingerprint(
        " Acme ", "INV-1", Decimal("10.00"), "usd"
    ) == invoice_fingerprint("acme", "inv-1", Decimal(10), "USD")
