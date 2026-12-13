from __future__ import annotations

import json
import os
import shutil
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from langgraph.types import Command
from pydantic import BaseModel, Field

from app.api.security import APIPrincipal, require_api_auth, require_finance_reviewer
from app.bursar.inspection import (
    BursarInspectionService,
    CaseDetail,
    CaseListResponse,
    DecisionResponse,
    EvidencePassportResponse,
    FindingsResponse,
    LedgerResponse,
    TimelineResponse,
)
from app.bursar.repository import BursarRepository
from app.bursar.workflow import LocalBursarWorkflowCoordinator
from app.graph.workflow import build_graph
from app.services.audit_chain import verify_chain
from app.switch_adapter import SwitchMessage
from app.switch_adapter.boundary import (
    LiveMattermostBursarBoundary,
    SwitchCommandRequest,
)

public_router = APIRouter()
router = APIRouter(dependencies=[Depends(require_api_auth)])

MAX_UPLOAD_FILES = 5
MAX_UPLOAD_FILE_BYTES = 10 * 1024 * 1024
ALLOWED_UPLOAD_TYPES = {
    ".pdf": {"application/pdf"},
    ".docx": {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    },
    ".xlsx": {"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"},
    ".xls": {"application/vnd.ms-excel"},
}

RUNS: dict[str, dict] = {}
RUN_GRAPHS: dict[str, object] = {}
CHECKPOINT_PATH = Path(
    os.getenv("BURSAR_CHECKPOINT_PATH", "data/processed/bursar-checkpoints.sqlite")
)
LIVE_BURSAR_BOUNDARY: LiveMattermostBursarBoundary | None = None
BURSAR_REPOSITORY = BursarRepository.from_environment_optional()
BURSAR_COORDINATOR = LocalBursarWorkflowCoordinator(repository=BURSAR_REPOSITORY)


class HumanVerificationSubmission(BaseModel):
    """Reviewer-confirmed values required before an accounting mutation."""

    vendor_name: str = Field(min_length=1)
    invoice_number: str = Field(min_length=1)
    total: Decimal
    currency: str = Field(min_length=3, max_length=3)
    reviewer_note: str = Field(min_length=1)
    reviewer_id: str | None = None
    evidence_references: list[str] = Field(min_length=1)
    correction_reason: str | None = None


@public_router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.get("/bursar/cases", response_model=CaseListResponse)
def list_bursar_cases() -> CaseListResponse:
    return _inspection().list_cases()


@router.get("/bursar/cases/{case_id}", response_model=CaseDetail)
def get_bursar_case(case_id: str) -> CaseDetail:
    try:
        return _inspection().case_detail(case_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Bursar case not found") from exc


@router.get("/bursar/cases/{case_id}/passport", response_model=EvidencePassportResponse)
def get_bursar_passport(case_id: str) -> EvidencePassportResponse:
    try:
        return EvidencePassportResponse(
            passport=_inspection().evidence_passport(case_id)
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Bursar case not found") from exc


@router.get("/bursar/cases/{case_id}/timeline", response_model=TimelineResponse)
def get_bursar_timeline(case_id: str) -> TimelineResponse:
    try:
        return TimelineResponse(events=_inspection().timeline(case_id))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Bursar case not found") from exc


@router.get("/bursar/cases/{case_id}/findings", response_model=FindingsResponse)
def get_bursar_findings(case_id: str) -> FindingsResponse:
    try:
        return _inspection().findings(case_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Bursar case not found") from exc


@router.get("/bursar/cases/{case_id}/decision", response_model=DecisionResponse)
def get_bursar_decision(case_id: str) -> DecisionResponse:
    try:
        return _inspection().decision(case_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Bursar case not found") from exc


@router.get("/bursar/cases/{case_id}/ledger", response_model=LedgerResponse)
def get_bursar_ledger(case_id: str) -> LedgerResponse:
    try:
        return _inspection().ledger(case_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Bursar case not found") from exc


@router.post("/switch/messages")
def receive_switch_message(message: SwitchMessage) -> dict:
    try:
        result = _live_boundary().receive_message(message)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return result.model_dump(mode="json")


@router.post("/switch/commands")
def receive_switch_command(
    request: SwitchCommandRequest,
    principal: APIPrincipal = Depends(require_finance_reviewer),  # noqa: B008
) -> dict:
    # The request actor is untrusted; identity comes from the authenticated principal.
    request = request.model_copy(
        update={"actor_id": principal.actor_id, "actor_type": "human"}
    )
    try:
        result = _live_boundary().receive_command(request)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return result.model_dump(mode="json")


@router.post("/runs")
async def create_run(files: list[UploadFile] = File(...)) -> dict:  # noqa: B008
    if not files or len(files) > MAX_UPLOAD_FILES:
        raise HTTPException(
            status_code=400, detail=f"upload must contain 1 to {MAX_UPLOAD_FILES} files"
        )
    run_id = str(uuid4())
    upload_dir = Path("data/uploads") / run_id
    upload_dir.mkdir(parents=True, exist_ok=True)

    uploaded_documents = []
    try:
        for index, file in enumerate(files):
            original_name = Path(file.filename or "").name
            suffix = Path(original_name).suffix.lower()
            if (
                not original_name
                or Path(file.filename or "").is_absolute()
                or original_name != file.filename
                or suffix not in ALLOWED_UPLOAD_TYPES
            ):
                raise HTTPException(status_code=415, detail="unsupported upload type")
            if (
                file.content_type
                and file.content_type not in ALLOWED_UPLOAD_TYPES[suffix]
            ):
                raise HTTPException(status_code=415, detail="unsupported upload type")
            safe_name = f"document-{index:03d}-{uuid4().hex}{suffix}"
            path = upload_dir / safe_name
            size = 0
            with path.open("wb") as destination:
                while chunk := await file.read(1024 * 1024):
                    size += len(chunk)
                    if size > MAX_UPLOAD_FILE_BYTES:
                        raise HTTPException(
                            status_code=413, detail="uploaded file is too large"
                        )
                    destination.write(chunk)
            uploaded_documents.append(
                {
                    "path": str(path),
                    "filename": original_name,
                    "document_type": "unknown",
                }
            )

        graph = build_graph(checkpoint_path=CHECKPOINT_PATH)
        result = graph.invoke(
            {"run_id": run_id, "uploaded_documents": uploaded_documents},
            config={"configurable": {"thread_id": run_id}},
        )
    except HTTPException:
        shutil.rmtree(upload_dir, ignore_errors=True)
        raise
    except Exception as exc:
        shutil.rmtree(upload_dir, ignore_errors=True)
        raise HTTPException(
            status_code=422, detail="document processing failed"
        ) from exc
    finally:
        for file in files:
            await file.close()

    RUNS[run_id] = result
    RUN_GRAPHS[run_id] = graph

    if result.get("requires_human_approval"):
        status = "requires_approval"
    elif (result.get("erp_result") or {}).get("status") == "posted":
        status = "posted"
    else:
        status = "completed"

    return {"run_id": run_id, "status": status, "result": result}


@router.get("/runs/{run_id}")
def get_run(run_id: str) -> dict:
    return RUNS.get(run_id, {"status": "not_found"})


@router.post("/runs/{run_id}/approve")
def approve_run(
    run_id: str,
    verification: HumanVerificationSubmission | None = None,
    principal: APIPrincipal = Depends(require_finance_reviewer),  # noqa: B008
) -> dict:
    return _resume_run(
        run_id,
        {
            "status": "approved",
            "approved_by": principal.actor_id,
            "verification": (
                {
                    **verification.model_dump(mode="json"),
                    "reviewer_id": principal.actor_id,
                }
                if verification
                else None
            ),
        },
    )


@router.post("/runs/{run_id}/reject")
def reject_run(
    run_id: str, principal: APIPrincipal = Depends(require_finance_reviewer)  # noqa: B008
) -> dict:
    return _resume_run(
        run_id,
        {"status": "rejected", "approved_by": principal.actor_id},
    )


@router.get("/runs/{run_id}/audit")
def get_audit(run_id: str) -> dict:
    audit_path = Path("data/processed/audit.jsonl")
    if not audit_path.exists():
        return {"run_id": run_id, "events": []}

    lines = [line for line in audit_path.read_text(encoding="utf-8").splitlines() if line]
    parsed = [json.loads(line) for line in lines]
    events = [
        line for line, event in zip(lines, parsed) if event.get("run_id") == run_id
    ]
    return {
        "run_id": run_id,
        "events": events,
        "chain_valid": verify_chain(parsed),
    }


def _resume_run(run_id: str, approval: dict) -> dict:
    graph = RUN_GRAPHS.get(run_id) or build_graph(checkpoint_path=CHECKPOINT_PATH)
    RUN_GRAPHS[run_id] = graph

    current = RUNS.get(run_id)
    snapshot = (
        graph.get_state({"configurable": {"thread_id": run_id}})
        if hasattr(graph, "get_state")
        else None
    )
    if current is None:
        current = snapshot.values if snapshot else {}
    next_nodes = getattr(snapshot, "next", ()) if snapshot else ()
    if not current and not next_nodes:
        return {"run_id": run_id, "status": "not_found"}
    if "__interrupt__" not in current and not next_nodes:
        return {
            "run_id": run_id,
            "status": "not_waiting_for_approval",
            "result": current,
        }

    result = graph.invoke(
        Command(resume=approval),
        config={"configurable": {"thread_id": run_id}},
    )
    RUNS[run_id] = result

    erp_status = (result.get("erp_result") or {}).get("status")
    if approval["status"] == "rejected":
        status = "rejected"
    elif erp_status == "posted":
        status = "posted"
    else:
        status = "completed"

    return {"run_id": run_id, "status": status, "result": result}


def _live_boundary() -> LiveMattermostBursarBoundary:
    global LIVE_BURSAR_BOUNDARY, BURSAR_COORDINATOR
    if LIVE_BURSAR_BOUNDARY is None:
        try:
            LIVE_BURSAR_BOUNDARY = LiveMattermostBursarBoundary.from_environment(
                repository=BURSAR_REPOSITORY
            )
            BURSAR_COORDINATOR = LIVE_BURSAR_BOUNDARY.coordinator
        except ValueError as exc:
            raise HTTPException(
                status_code=503,
                detail="live Switch configuration is unavailable; set SWITCH_BASE_URL, SWITCH_TOKEN, SWITCH_TEAM_ID, and SWITCH_CHANNEL_ID",
            ) from exc
    return LIVE_BURSAR_BOUNDARY


def configure_live_boundary(boundary: LiveMattermostBursarBoundary | None) -> None:
    """Inject a boundary for tests or replace the process-local live boundary."""
    global LIVE_BURSAR_BOUNDARY, BURSAR_COORDINATOR
    LIVE_BURSAR_BOUNDARY = boundary
    if boundary is not None:
        BURSAR_COORDINATOR = boundary.coordinator
    else:
        BURSAR_COORDINATOR = LocalBursarWorkflowCoordinator()


def configure_bursar_coordinator(coordinator: LocalBursarWorkflowCoordinator) -> None:
    """Inject the in-memory coordinator for read-only query tests or hosting."""
    global BURSAR_COORDINATOR
    BURSAR_COORDINATOR = coordinator


def _inspection() -> BursarInspectionService:
    return BursarInspectionService(BURSAR_COORDINATOR)
