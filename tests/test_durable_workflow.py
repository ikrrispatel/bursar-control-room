from concurrent.futures import ThreadPoolExecutor

import pytest

from app.bursar.durable import DurableCaseStore, IdempotencyConflict, InvalidTransition


def test_restart_replays_state_and_accounting_effect_once(tmp_path) -> None:
    path = tmp_path / "workflow.db"
    store = DurableCaseStore(path)
    store.transition("case-1", "received", idempotency_key="case-1-receive")
    store.transition("case-1", "extracted", idempotency_key="case-1-extract")
    store.transition("case-1", "approved", idempotency_key="case-1-approve")
    assert (
        store.record_accounting_effect("case-1", "case-1-post", "sandbox-1")
        == "sandbox-1"
    )
    store.close()
    restored = DurableCaseStore(path)
    assert restored.current_state("case-1") == "approved"
    assert [event.to_state for event in restored.replay("case-1")] == [
        "received",
        "extracted",
        "approved",
    ]
    assert (
        restored.record_accounting_effect("case-1", "case-1-post", "sandbox-1")
        == "sandbox-1"
    )


def test_invalid_transition_and_key_reuse_are_rejected(tmp_path) -> None:
    store = DurableCaseStore(tmp_path / "workflow.db")
    store.transition("case-1", "received", idempotency_key="same-key")
    with pytest.raises(InvalidTransition):
        store.transition("case-1", "posted", idempotency_key="other-key")
    with pytest.raises(IdempotencyConflict):
        store.transition("case-1", "extracted", idempotency_key="same-key")


def test_concurrent_idempotent_transition_has_one_event(tmp_path) -> None:
    store = DurableCaseStore(tmp_path / "workflow.db")
    with ThreadPoolExecutor(max_workers=4) as pool:
        events = list(
            pool.map(
                lambda _: store.transition(
                    "case-1", "received", idempotency_key="same-key"
                ),
                range(4),
            )
        )
    assert {event.sequence for event in events} == {1}
    assert len(store.replay("case-1")) == 1
