from __future__ import annotations

import hashlib
import json
from typing import Any


def event_hash(previous_hash: str, event: dict[str, Any]) -> str:
    canonical = json.dumps(
        {"previous_hash": previous_hash, "event": event},
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def verify_chain(events: list[dict[str, Any]]) -> bool:
    previous = "0" * 64
    for event in events:
        if event.get("previous_hash") != previous or event.get("hash") != event_hash(
            previous,
            {k: v for k, v in event.items() if k not in {"hash", "previous_hash"}},
        ):
            return False
        previous = event["hash"]
    return True
