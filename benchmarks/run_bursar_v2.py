from __future__ import annotations

import json
import platform
import tempfile
import time
from pathlib import Path

from app.bursar.durable import DurableCaseStore
from app.services.extraction import extract_invoice_text


def main() -> None:
    iterations = 250
    text = """Invoice Number: INV-BENCH-001
Vendor: Acme Supplies
Currency: USD
Widget 2 10.00 20.00
Subtotal: USD 20.00
Tax: USD 2.00
Total: USD 22.00
"""
    started = time.perf_counter()
    for _ in range(iterations):
        extract_invoice_text(text)
    extraction_seconds = time.perf_counter() - started

    with tempfile.TemporaryDirectory(prefix="bursar-benchmark-") as directory:
        store = DurableCaseStore(Path(directory) / "workflow.db")
        started = time.perf_counter()
        for index in range(iterations):
            case_id = f"bench-{index}"
            store.transition(case_id, "received", idempotency_key=f"{case_id}-received")
            store.transition(case_id, "extracted", idempotency_key=f"{case_id}-extracted")
            store.transition(case_id, "approved", idempotency_key=f"{case_id}-approved")
        workflow_seconds = time.perf_counter() - started
        store.close()

    result = {
        "workload": {"iterations": iterations, "document": "synthetic text fixture", "workflow": "SQLite durable transitions"},
        "environment": {"python": platform.python_version(), "platform": platform.platform()},
        "measurements": {
            "extraction_documents_per_second": round(iterations / extraction_seconds, 2),
            "workflow_cases_per_second": round(iterations / workflow_seconds, 2),
            "extraction_seconds": round(extraction_seconds, 6),
            "workflow_seconds": round(workflow_seconds, 6),
        },
        "limitations": ["Synthetic text only; no OCR or real PDF latency.", "Single local SQLite process; not a multi-node capacity claim."],
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
