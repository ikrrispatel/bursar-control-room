from __future__ import annotations

import hashlib
import json
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.services.audit_chain import event_hash

AUDIT_PATH = Path("data/processed/audit.jsonl")
_PATH_LOCKS: dict[str, threading.Lock] = {}
_PATH_LOCKS_GUARD = threading.Lock()


def _path_lock(path: Path) -> threading.Lock:
    key = str(path.resolve())
    with _PATH_LOCKS_GUARD:
        return _PATH_LOCKS.setdefault(key, threading.Lock())


def _ensure_chain(path: Path) -> None:
    if not path.exists():
        return
    lines = [line for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    events = [json.loads(line) for line in lines]
    if not events or all("hash" in event and "previous_hash" in event for event in events):
        return
    previous_hash = "0" * 64
    migrated = []
    for event in events:
        event.pop("hash", None)
        event.pop("previous_hash", None)
        event["previous_hash"] = previous_hash
        event["hash"] = event_hash(
            previous_hash,
            {key: value for key, value in event.items() if key != "previous_hash"},
        )
        previous_hash = event["hash"]
        migrated.append(event)
    path.write_text(
        "".join(json.dumps(event, default=str) + "\n" for event in migrated),
        encoding="utf-8",
    )


def stable_hash(payload: Any) -> str:
    data = json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def make_event_id(run_id: str, node_name: str, input_hash: str) -> str:
    raw = f"{run_id}:{node_name}:{input_hash}".encode()
    return hashlib.sha256(raw).hexdigest()[:24]


def existing_event_ids(path: Path) -> set[str]:
    if not path.exists():
        return set()

    ids = set()
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if line.strip():
            ids.add(json.loads(line)["event_id"])
    return ids


def write_audit_event(
    run_id: str,
    node_name: str,
    node_input: dict,
    output_summary: dict,
    risk_delta: dict | None = None,
    decision: dict | None = None,
    parser_or_model_name: str | None = None,
    errors: list[dict] | None = None,
    path: Path = AUDIT_PATH,
) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)

    input_hash = stable_hash(node_input)
    event_id = make_event_id(run_id, node_name, input_hash)
    with _path_lock(path):
        _ensure_chain(path)
        if event_id in existing_event_ids(path):
            return {"event_id": event_id, "status": "already_written"}

        previous_hash = "0" * 64
        if path.exists():
            lines = [line for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
            if lines:
                previous_hash = json.loads(lines[-1])["hash"]
        event = {
            "event_id": event_id,
            "timestamp": datetime.now(UTC).isoformat(),
            "run_id": run_id,
            "node_name": node_name,
            "input_hash": input_hash,
            "output_summary": output_summary,
            "risk_delta": risk_delta or {},
            "decision": decision or {},
            "parser_or_model_name": parser_or_model_name,
            "errors": errors or [],
            "previous_hash": previous_hash,
        }
        event["hash"] = event_hash(
            previous_hash,
            {key: value for key, value in event.items() if key != "previous_hash"},
        )

        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(event, default=str) + "\n")

    return event
