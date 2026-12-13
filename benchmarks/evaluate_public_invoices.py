from __future__ import annotations

import argparse
import json
import re
import time
import unicodedata
from pathlib import Path
from statistics import mean
from typing import Any

from rapidfuzz import fuzz

from app.services.extraction import extract_invoice_document


def normalize(value: Any) -> str:
    folded = "".join(
        c
        for c in unicodedata.normalize("NFKD", str(value or "").casefold())
        if not unicodedata.combining(c)
    )
    return re.sub(r"[^a-z0-9]+", " ", folded).strip()


def normalize_identifier(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "", normalize(value))


def field_match(field: str, expected: Any, predicted: Any) -> bool:
    if field == "vendor_name":
        return fuzz.token_set_ratio(normalize(expected), normalize(predicted)) >= 88
    if field == "invoice_number":
        return normalize_identifier(expected) == normalize_identifier(predicted)
    return normalize(expected) == normalize(predicted)


def money(value: Any) -> float | None:
    if value in (None, ""):
        return None
    raw = (
        str(value).replace(".", "").replace(",", ".")
        if "," in str(value)
        else str(value)
    )
    try:
        return round(float(raw), 2)
    except ValueError:
        return None


def f1(tp: int, fp: int, fn: int) -> dict[str, float]:
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {
        "precision": precision,
        "recall": recall,
        "f1": 2 * precision * recall / (precision + recall)
        if precision + recall
        else 0.0,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--images", type=Path, required=True)
    parser.add_argument("--annotations", type=Path, required=True)
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--label", default="evaluation")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    annotations = {
        path.stem: json.loads(path.read_text(encoding="utf-8"))
        for path in args.annotations.rglob("*.txt")
    }
    images = sorted(
        path
        for path in args.images.rglob("*")
        if path.suffix.lower() in {".jpg", ".jpeg", ".png"}
    )
    selected = [path for path in images if path.stem in annotations][
        args.start : args.start + args.limit
    ]
    fields = {"invoice_number": [0, 0, 0], "vendor_name": [0, 0, 0], "total": [0, 0, 0]}
    monetary_errors: list[float] = []
    latencies: list[float] = []
    failures = 0
    confidences: list[float] = []
    document_correctness: list[int] = []
    failures_by_document: list[dict[str, Any]] = []

    for image in selected:
        truth = annotations[image.stem]
        started = time.perf_counter()
        try:
            extracted = extract_invoice_document(image)
        except Exception:  # noqa: BLE001 - evaluation records OCR failure as data
            failures += 1
            latencies.append(time.perf_counter() - started)
            continue
        latencies.append(time.perf_counter() - started)
        confidences.append(extracted.confidence)
        correct_required = 0
        for field, truth_key in (
            ("invoice_number", "invoice_number"),
            ("vendor_name", "company"),
        ):
            expected, predicted = (
                normalize(truth.get(truth_key)),
                normalize(extracted.fields.get(field)),
            )
            if not expected:
                continue
            if field_match(field, expected, predicted):
                fields[field][0] += 1
                correct_required += 1
            elif predicted:
                fields[field][1] += 1
            else:
                fields[field][2] += 1
        expected_total, predicted_total = (
            money(truth.get("total")),
            money(extracted.fields.get("total")),
        )
        if expected_total is not None:
            if predicted_total is not None:
                fields["total"][0 if predicted_total == expected_total else 1] += 1
                monetary_errors.append(abs(predicted_total - expected_total))
                correct_required += predicted_total == expected_total
            else:
                fields["total"][2] += 1
        document_correctness.append(int(correct_required == 3))
        if correct_required != 3 and len(failures_by_document) < 25:
            failures_by_document.append(
                {
                    "document": image.name,
                    "truth": {
                        "invoice_number": truth.get("invoice_number"),
                        "company": truth.get("company"),
                        "total": truth.get("total"),
                    },
                    "predicted": {
                        "invoice_number": extracted.fields.get("invoice_number"),
                        "vendor_name": extracted.fields.get("vendor_name"),
                        "total": extracted.fields.get("total"),
                    },
                }
            )

    results = {
        "dataset": {
            "name": "Zenodo invoice and receipt dataset",
            "doi": "10.5281/zenodo.6371710",
            "license": "CC BY 4.0",
            "selected_documents": len(selected),
            "limit": args.limit,
            "split": args.label,
            "start": args.start,
        },
        "method": {
            "ocr": "RapidOCR local pipeline",
            "extractor": "app.services.extraction.extract_invoice_text",
            "matching": "normalized exact match; monetary values rounded to cents",
            "line_items": "not annotated by this corpus; not scored",
        },
        "metrics": {
            "fields": {name: f1(*values) for name, values in fields.items()},
            "vendor_identification_accuracy": fields["vendor_name"][0] / len(selected)
            if selected
            else None,
            "vendor_annotated_recall": f1(*fields["vendor_name"])["recall"],
            "vendor_document_accuracy": fields["vendor_name"][0] / len(selected)
            if selected
            else None,
            "mean_absolute_monetary_error": mean(monetary_errors)
            if monetary_errors
            else None,
            "ocr_failure_rate": failures / len(selected) if selected else None,
            "mean_latency_seconds": mean(latencies) if latencies else None,
            "p95_latency_seconds": sorted(latencies)[
                max(0, int(len(latencies) * 0.95) - 1)
            ]
            if latencies
            else None,
            "confidence_mean": mean(confidences) if confidences else None,
            "document_required_field_accuracy": mean(document_correctness)
            if document_correctness
            else None,
        },
        "failure_cases": failures_by_document,
        "limitations": [
            "Corpus annotations are Portuguese and contain missing/ambiguous labels; no values were imputed.",
            "The measured engine is RapidOCR with deterministic Portuguese/English field rules; OCR substitutions and receipt-versus-invoice identifier semantics remain failure sources.",
            "Line-item extraction and OCR confidence calibration require a corpus with line-item labels and calibrated OCR probabilities.",
        ],
    }
    args.output.write_text(
        json.dumps(results, indent=2, ensure_ascii=False, default=str) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(results, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
