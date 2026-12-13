from __future__ import annotations

import json
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from app.bursar.durable import DurableCaseStore


def run(workload: int, workers: int) -> dict[str, float | int]:
    with tempfile.TemporaryDirectory(prefix="bursar-reliability-") as directory:
        store = DurableCaseStore(Path(directory) / "workflow.db")

        def submit(index: int) -> None:
            case_id = f"case-{index}"
            store.transition(case_id, "received", idempotency_key=f"{case_id}:received")
            store.transition(
                case_id, "extracted", idempotency_key=f"{case_id}:extracted"
            )
            store.transition(case_id, "approved", idempotency_key=f"{case_id}:approved")
            store.record_accounting_effect(
                case_id, f"{case_id}:post", f"sandbox-{index}"
            )
            store.record_accounting_effect(
                case_id, f"{case_id}:post", f"sandbox-{index}"
            )

        started = time.perf_counter()
        with ThreadPoolExecutor(max_workers=workers) as pool:
            list(pool.map(submit, range(workload)))
        elapsed = time.perf_counter() - started
        replayed = sum(len(store.replay(f"case-{index}")) for index in range(workload))
        store.close()
        return {
            "workload": workload,
            "workers": workers,
            "elapsed_seconds": round(elapsed, 6),
            "cases_per_second": round(workload / elapsed, 2),
            "replayed_events": replayed,
        }


def main() -> None:
    results = [
        run(workload, workers) for workload, workers in ((100, 1), (100, 4), (500, 16))
    ]
    output = {
        "runs": results,
        "limitations": [
            "One SQLite process and one local Apple Silicon host; not a multi-node benchmark.",
            "The workload exercises durable transitions and duplicate accounting effects, not OCR or network ERP latency.",
        ],
    }
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
