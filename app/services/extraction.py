"""Deterministic invoice extraction with explicit uncertainty and provenance.

The parser is intentionally conservative: it extracts only fields supported by
visible text and reports missing/ambiguous fields for human review. PDF parsing
is delegated to the bounded parser adapters; financial correctness is validated
separately and is never delegated to a model.
"""

import re
import subprocess
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

TOTAL_RE = re.compile(
    r"(?<!sub)(?:grand\s+)?total\s*[:\s]+(?:EUR|€)?\s*([0-9][0-9,]*\.?[0-9]*)",
    re.IGNORECASE,
)
INVOICE_NUMBER_RE = re.compile(
    r"invoice\s*(?:no\.?|number)?\s*[:#\-\s]+([A-Z0-9-]+)", re.IGNORECASE
)
VENDOR_RE = re.compile(r"(?:vendor|supplier|seller)\s*[:\-]\s*(.+)", re.IGNORECASE)
CURRENCY_RE = re.compile(r"\b(EUR|USD|GBP|CHF|CAD|AUD|CNY)\b|€|\$|£", re.IGNORECASE)
SUBTOTAL_RE = re.compile(
    r"subtotal\s*[:\s]+(?:[A-Z]{3}\s*)?([0-9][0-9,]*\.?[0-9]*)", re.IGNORECASE
)
TAX_RE = re.compile(
    r"(?:tax|vat)\s*(?:total|amount)?\s*[:\s]+(?:[A-Z]{3}\s*)?([0-9][0-9,]*\.?[0-9]*)",
    re.IGNORECASE,
)
DATE_RE = re.compile(
    r"(?:invoice\s+date|issue\s+date|date)\s*[:\-]\s*(\d{4}-\d{2}-\d{2})", re.IGNORECASE
)
LINE_RE = re.compile(
    r"^\s*(?:item\s+)?(?P<description>[A-Za-z][\w /-]{2,})\s+"
    r"(?P<quantity>\d+(?:\.\d+)?)\s+(?P<unit_price>\d+(?:\.\d{1,2})?)\s+"
    r"(?P<line_total>\d+(?:\.\d{1,2})?)\s*$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class EvidenceSpan:
    field: str
    value: str
    start: int
    end: int


@dataclass
class ExtractionResult:
    """Structured extraction output; absent required fields stay absent."""

    fields: dict[str, Any]
    evidence: list[EvidenceSpan] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    confidence: float = 0.0
    requires_human_review: bool = True


_CURRENCY_SYMBOLS = {"€": "EUR", "$": "USD", "£": "GBP"}


def extract_invoice_text(text: str) -> ExtractionResult:
    """Extract invoice fields from text without inventing defaults."""
    if not text.strip():
        return ExtractionResult({}, warnings=["empty_document"], confidence=0.0)

    fields: dict[str, Any] = {}
    evidence: list[EvidenceSpan] = []
    warnings: list[str] = []

    def capture(
        name: str, match: re.Match[str] | None, transform=lambda value: value.strip()
    ) -> None:
        if match:
            raw = match.group(1)
            fields[name] = transform(raw)
            evidence.append(EvidenceSpan(name, raw, match.start(1), match.end(1)))

    capture("invoice_number", INVOICE_NUMBER_RE.search(text))
    capture("vendor_name", VENDOR_RE.search(text))
    capture("subtotal", SUBTOTAL_RE.search(text), _parse_money)
    capture("tax_total", TAX_RE.search(text), _parse_money)
    capture("total", TOTAL_RE.search(text), _parse_money)
    capture("issue_date", DATE_RE.search(text), date.fromisoformat)

    currency = CURRENCY_RE.search(text)
    if currency:
        token = currency.group(1) or currency.group(0)
        fields["currency"] = _CURRENCY_SYMBOLS.get(token, token.upper())
        evidence.append(
            EvidenceSpan("currency", token, currency.start(), currency.end())
        )
    else:
        warnings.append("currency_missing")

    line_items = []
    for line in text.splitlines():
        match = LINE_RE.match(line)
        if match:
            values = match.groupdict()
            line_items.append(
                {
                    "description": values["description"].strip(),
                    "quantity": _parse_money(values["quantity"]),
                    "unit_price": _parse_money(values["unit_price"]),
                    "line_total": _parse_money(values["line_total"]),
                }
            )
    fields["line_items"] = line_items

    required = {"invoice_number", "vendor_name", "currency", "total"}
    missing = sorted(required - fields.keys())
    warnings.extend(f"missing_{name}" for name in missing)
    if (
        fields.get("subtotal") is not None
        and fields.get("tax_total") is not None
        and fields.get("total") is not None
        and fields["subtotal"] + fields["tax_total"] != fields["total"]
    ):
        warnings.append("subtotal_tax_total_mismatch")
    if not line_items:
        warnings.append("line_items_missing")

    confidence = max(
        0.0,
        min(
            1.0,
            (len(required - set(missing)) / len(required)) - (0.15 if warnings else 0),
        ),
    )
    return ExtractionResult(
        fields=fields,
        evidence=evidence,
        warnings=warnings,
        confidence=confidence,
        requires_human_review=bool(warnings) or confidence < 0.9,
    )


def extract_invoice_document(path: str | Path) -> ExtractionResult:
    """Parse a supported document, then run deterministic text extraction."""
    file_path = Path(path)
    if file_path.suffix.lower() in {".txt", ".md", ".csv"}:
        return extract_invoice_text(file_path.read_text(encoding="utf-8"))
    if file_path.suffix.lower() in {".jpg", ".jpeg", ".png", ".tiff", ".bmp"}:
        try:
            from rapidocr import RapidOCR

            ocr_result = RapidOCR()(file_path)
            text = "\n".join(ocr_result.txts or ())
        except (ImportError, OSError, RuntimeError, ValueError) as exc:
            raise ValueError("image OCR is unavailable or failed") from exc
        result = extract_invoice_text(text)
        result.warnings.insert(0, "ocr_fallback:rapidocr")
        return result
    if file_path.suffix.lower() == ".pdf":
        from app.services.parser import DoclingAdapter, LiteParseAdapter

        try:
            parsed = LiteParseAdapter().parse(file_path, document_type="invoice")
        except (
            OSError,
            ValueError,
            RuntimeError,
            subprocess.SubprocessError,
        ) as liteparse_error:
            try:
                parsed = DoclingAdapter().parse(file_path, document_type="invoice")
            except Exception as docling_error:
                raise ValueError(
                    "PDF parsing failed in both bounded adapters"
                ) from docling_error
            result = extract_invoice_text(parsed.text)
            result.warnings.insert(
                0, f"liteparse_failed:{type(liteparse_error).__name__}"
            )
            return result
        return extract_invoice_text(parsed.text)
    raise ValueError(f"Unsupported file type: {file_path.suffix}")


def extract_text(path: str) -> str:
    suffix = Path(path).suffix.lower()
    if suffix == ".pdf":
        raise ValueError("PDF extraction requires LiteParse or Docling adapter")
    raise ValueError(f"Unsupported file type: {suffix}")


def extract_invoice_stub(text: str) -> dict:
    """Backward-compatible adapter; new code should use ``extract_invoice_text``."""
    result = extract_invoice_text(text)
    return {
        "invoice_number": result.fields.get("invoice_number", "UNKNOWN"),
        "vendor_name": result.fields.get("vendor_name", "UNKNOWN_VENDOR"),
        "vendor_iban": None,
        "vat_number": None,
        "issue_date": result.fields.get("issue_date"),
        "due_date": None,
        "currency": result.fields.get("currency", "EUR"),
        "subtotal": result.fields.get("subtotal", Decimal(0)),
        "vat_total": result.fields.get("tax_total", Decimal(0)),
        "total": result.fields.get("total", Decimal(0)),
        "line_items": result.fields.get("line_items", []),
        "warnings": result.warnings,
        "confidence": result.confidence,
        "requires_human_review": result.requires_human_review,
    }


def _parse_money(value: str) -> Decimal:
    normalized = value.replace(",", "").strip()
    try:
        return Decimal(normalized)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid money amount: {value}") from exc
