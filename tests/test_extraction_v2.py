from decimal import Decimal

from app.services.extraction import extract_invoice_text


def test_extraction_returns_fields_line_items_and_evidence() -> None:
    result = extract_invoice_text(
        """Invoice Number: INV-2026-001
Vendor: Acme BV
Invoice Date: 2026-01-05
Currency: EUR
Widget 2 10.00 20.00
Subtotal: EUR 20.00
VAT: EUR 4.00
Total: EUR 24.00
"""
    )
    assert result.fields["invoice_number"] == "INV-2026-001"
    assert result.fields["vendor_name"] == "Acme BV"
    assert result.fields["total"] == Decimal("24.00")
    assert result.fields["line_items"][0]["line_total"] == Decimal("20.00")
    assert {span.field for span in result.evidence} >= {
        "invoice_number",
        "vendor_name",
        "total",
    }
    assert result.requires_human_review is False


def test_extraction_never_invents_missing_fields() -> None:
    result = extract_invoice_text("Total: USD 12.00")
    assert "vendor_name" not in result.fields
    assert "missing_vendor_name" in result.warnings
    assert result.requires_human_review is True
