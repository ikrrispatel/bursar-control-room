from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any

CRITICAL_FINANCIAL_FIELDS = ("vendor_name", "invoice_number", "total", "currency")


def _values_match(field: str, submitted: Any, extracted: Any) -> bool:
    if field == "total":
        try:
            return Decimal(str(submitted)) == Decimal(str(extracted))
        except (InvalidOperation, TypeError):
            return False
    return str(submitted).strip().casefold() == str(extracted).strip().casefold()


def validate_human_verification(
    verification: dict[str, Any] | None,
    extracted_invoice: dict[str, Any] | None,
) -> tuple[bool, str | None]:
    """Require explicit reviewer assertions before any accounting mutation."""
    if not verification:
        return False, "human_verification_required"
    if not verification.get("reviewer_note", "").strip():
        return False, "reviewer_note_required"
    if not verification.get("reviewer_id", "").strip():
        return False, "reviewer_identity_required"
    evidence = verification.get("evidence_references") or []
    if not isinstance(evidence, list) or not all(
        isinstance(item, str) and item.strip() for item in evidence
    ):
        return False, "supporting_evidence_required"
    missing = [
        field
        for field in CRITICAL_FINANCIAL_FIELDS
        if verification.get(field) in (None, "")
    ]
    if missing:
        return False, f"missing_verified_fields:{','.join(missing)}"
    if not extracted_invoice:
        return False, "extraction_incomplete"
    missing_extracted = [
        field
        for field in CRITICAL_FINANCIAL_FIELDS
        if extracted_invoice.get(field) in (None, "")
    ]
    if missing_extracted:
        return False, f"extraction_incomplete:{','.join(missing_extracted)}"
    corrections = []
    for field in CRITICAL_FINANCIAL_FIELDS:
        submitted = verification.get(field)
        extracted = extracted_invoice.get(field)
        if not _values_match(field, submitted, extracted):
            corrections.append(field)
    if corrections and not verification.get("correction_reason", "").strip():
        return False, "correction_reason_required"
    return True, None
