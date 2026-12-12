from __future__ import annotations

import json
import sqlite3
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class InvalidTransition(ValueError):
    pass


class IdempotencyConflict(ValueError):
    pass


_TRANSITIONS = {
    "received": {"extracted", "failed"},
    "extracted": {"review_required", "approved", "failed"},
    "review_required": {"approved", "rejected", "failed"},
    "approved": {"posted", "failed"},
    "rejected": set(),
    "posted": set(),
    "failed": {"received", "review_required"},
}


@dataclass(frozen=True)
class WorkflowEvent:
    sequence: int
    case_id: str
    from_state: str | None
    to_state: str
    payload: dict[str, Any]


class DurableCaseStore:
    """SQLite-backed transition log with idempotent financial effects.

    This is the local durable execution kernel. It deliberately does not claim
    to replace a multi-node Temporal/PostgreSQL deployment; its contract makes
    the recovery and exactly-once invariants executable and portable.
    """

    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        self._lock = threading.RLock()
        self._connection = sqlite3.connect(
            self.path, timeout=10, check_same_thread=False
        )
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA journal_mode=WAL")
        self._connection.execute("PRAGMA busy_timeout=10000")
        self._connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS workflow_cases (case_id TEXT PRIMARY KEY, state TEXT NOT NULL, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS workflow_events (case_id TEXT NOT NULL, sequence INTEGER NOT NULL, from_state TEXT, to_state TEXT NOT NULL, payload_json TEXT NOT NULL, PRIMARY KEY(case_id, sequence));
            CREATE TABLE IF NOT EXISTS workflow_idempotency (key TEXT PRIMARY KEY, operation TEXT NOT NULL, result_json TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS accounting_effects (case_id TEXT PRIMARY KEY, idempotency_key TEXT UNIQUE NOT NULL, transaction_id TEXT NOT NULL);
            """
        )
        self._connection.commit()

    def close(self) -> None:
        self._connection.close()

    def current_state(self, case_id: str) -> str | None:
        row = self._connection.execute(
            "SELECT state FROM workflow_cases WHERE case_id = ?", (case_id,)
        ).fetchone()
        return row["state"] if row else None

    def transition(
        self,
        case_id: str,
        to_state: str,
        *,
        idempotency_key: str,
        payload: dict[str, Any] | None = None,
    ) -> WorkflowEvent:
        payload = payload or {}
        with self._lock, self._connection:
            prior = self._connection.execute(
                "SELECT operation, result_json FROM workflow_idempotency WHERE key = ?",
                (idempotency_key,),
            ).fetchone()
            if prior:
                if prior["operation"] != f"transition:{case_id}:{to_state}":
                    raise IdempotencyConflict(
                        "idempotency key was used for another operation"
                    )
                data = json.loads(prior["result_json"])
                return WorkflowEvent(**data)
            current = self.current_state(case_id)
            if current is not None and to_state not in _TRANSITIONS.get(current, set()):
                raise InvalidTransition(
                    f"cannot transition {case_id} from {current} to {to_state}"
                )
            sequence = self._connection.execute(
                "SELECT COALESCE(MAX(sequence), 0) + 1 AS next FROM workflow_events WHERE case_id = ?",
                (case_id,),
            ).fetchone()["next"]
            event = WorkflowEvent(sequence, case_id, current, to_state, payload)
            self._connection.execute(
                "INSERT INTO workflow_cases(case_id,state) VALUES (?,?) ON CONFLICT(case_id) DO UPDATE SET state=excluded.state, updated_at=CURRENT_TIMESTAMP",
                (case_id, to_state),
            )
            self._connection.execute(
                "INSERT INTO workflow_events VALUES (?,?,?,?,?)",
                (
                    case_id,
                    sequence,
                    current,
                    to_state,
                    json.dumps(payload, sort_keys=True),
                ),
            )
            self._connection.execute(
                "INSERT INTO workflow_idempotency VALUES (?,?,?)",
                (
                    idempotency_key,
                    f"transition:{case_id}:{to_state}",
                    json.dumps(event.__dict__, sort_keys=True),
                ),
            )
            return event

    def record_accounting_effect(
        self, case_id: str, idempotency_key: str, transaction_id: str
    ) -> str:
        with self._lock, self._connection:
            row = self._connection.execute(
                "SELECT transaction_id, idempotency_key FROM accounting_effects WHERE case_id = ?",
                (case_id,),
            ).fetchone()
            if row:
                if row["idempotency_key"] != idempotency_key:
                    raise IdempotencyConflict(
                        "case already has a different accounting effect"
                    )
                return row["transaction_id"]
            self._connection.execute(
                "INSERT INTO accounting_effects VALUES (?,?,?)",
                (case_id, idempotency_key, transaction_id),
            )
            return transaction_id

    def replay(self, case_id: str) -> list[WorkflowEvent]:
        rows = self._connection.execute(
            "SELECT * FROM workflow_events WHERE case_id = ? ORDER BY sequence",
            (case_id,),
        ).fetchall()
        return [
            WorkflowEvent(
                r["sequence"],
                r["case_id"],
                r["from_state"],
                r["to_state"],
                json.loads(r["payload_json"]),
            )
            for r in rows
        ]
