from pathlib import Path

from app.bursar.repository import BursarRepository


def test_repository_persists_idempotency_and_accounting_contract(
    tmp_path: Path,
) -> None:
    repository = BursarRepository(tmp_path / "bursar.db")
    assert repository.save_idempotency_result(
        "case-1-post", "accounting", {"status": "posted"}
    )
    assert not repository.save_idempotency_result(
        "case-1-post", "accounting", {"status": "posted"}
    )
    assert repository.get_idempotency_result("case-1-post") == {"status": "posted"}
    assert repository.save_accounting_posting(
        "case-1", "case-1-post", "sandbox-1", {"status": "posted"}
    )
    assert not repository.save_accounting_posting(
        "case-1", "case-1-post", "sandbox-1", {"status": "posted"}
    )
    assert repository.get_accounting_posting("case-1")["transaction_id"] == "sandbox-1"
