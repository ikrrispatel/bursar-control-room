from app.financial.verification import (
    validate_human_verification,
)

INVOICE = {
    "vendor_name": "Acme Ltd",
    "invoice_number": "INV-42",
    "total": "123.45",
    "currency": "USD",
}


def verified(**overrides):
    value = {
        **INVOICE,
        "reviewer_note": "Compared with the source document.",
    }
    value.update(overrides)
    return value


def test_missing_verification_is_fail_closed():
    assert validate_human_verification(None, INVOICE) == (
        False,
        "human_verification_required",
    )


def test_missing_vendor_cannot_post():
    ok, reason = validate_human_verification(verified(vendor_name=""), INVOICE)
    assert not ok
    assert reason == "missing_verified_fields:vendor_name"


def test_incorrect_amount_cannot_post():
    ok, reason = validate_human_verification(verified(total="999.00"), INVOICE)
    assert not ok
    assert reason == "verified_value_mismatch:total"


def test_incomplete_extraction_cannot_post():
    ok, reason = validate_human_verification(verified(), None)
    assert not ok
    assert reason == "extraction_incomplete"


def test_matching_fields_and_reviewer_note_are_accepted():
    assert validate_human_verification(verified(), INVOICE) == (True, None)
