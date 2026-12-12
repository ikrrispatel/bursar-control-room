from app.services.audit_chain import event_hash, verify_chain


def test_audit_chain_detects_tampering() -> None:
    first = {"event_id": "1", "event_type": "created"}
    first["previous_hash"] = "0" * 64
    first["hash"] = event_hash(
        first["previous_hash"], {"event_id": "1", "event_type": "created"}
    )
    second = {"event_id": "2", "event_type": "approved", "previous_hash": first["hash"]}
    second["hash"] = event_hash(
        second["previous_hash"], {"event_id": "2", "event_type": "approved"}
    )
    assert verify_chain([first, second])
    second["event_type"] = "rejected"
    assert not verify_chain([first, second])
