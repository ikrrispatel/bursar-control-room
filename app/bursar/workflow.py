from __future__ import annotations

from decimal import Decimal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

from app.agents import AgentExtractionInput, AgentProvider
from app.bursar.checks import FixtureCheckResult, InvoiceIntake, run_fixture_checks
from app.bursar.decisions import apply_human_decision, create_simulated_ledger_entry
from app.bursar.models import (
    AgentFinding,
    AuditEvent,
    BursarCase,
    CaseStatus,
    HumanDecision,
    SimulatedLedgerEntry,
    utc_now,
)
from app.bursar.passport import EvidencePassport
from app.bursar.repository import BursarRepository
from app.bursar.timeline import CaseTimelineService
from app.financial.verification import validate_human_verification
from app.switch_adapter import (
    AgentRole,
    CaseCorrelation,
    LocalFixtureSwitchAdapter,
    MessageType,
    SwitchAdapter,
    SwitchMessage,
)


class IntakeAcknowledgementPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str
    status: str
    message: str
    vendor_name: str
    invoice_number: str
    amount: str
    currency: str


class FindingPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str
    finding_type: str
    status: str
    explanation: str
    evidence: list[dict] = Field(default_factory=list)
    vendor_name: str | None = None
    invoice_number: str | None = None
    amount: str | None = None
    currency: str | None = None


class DecisionRequestPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str
    current_status: str
    findings: list[FindingPayload]
    evidence: list[dict]
    allowed_actions: list[str]
    vendor_name: str
    invoice_number: str
    amount: str
    currency: str


class DecisionRecordedPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str
    action: str
    actor_id: str
    reason: str | None = None
    status: str


class LedgerResultPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str
    status: str
    entry_id: str
    amount: str
    currency: str
    approved_by: str


class BursarWorkflowResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case: BursarCase
    checks: FixtureCheckResult
    messages: list[SwitchMessage]
    audit_events: list[AuditEvent] = Field(default_factory=list)
    ledger_entry: SimulatedLedgerEntry | None = None
    evidence_passport: EvidencePassport


class LocalBursarWorkflowCoordinator:
    """Coordinates deterministic Bursar state with a local Switch adapter."""

    def __init__(
        self,
        adapter: SwitchAdapter | None = None,
        agent_provider: AgentProvider | None = None,
        repository: BursarRepository | None = None,
    ) -> None:
        self.adapter = adapter or LocalFixtureSwitchAdapter()
        self.agent_provider = agent_provider
        self.repository = repository
        self.cases: dict[str, BursarCase] = {}
        self.checks: dict[str, FixtureCheckResult] = {}
        self.messages: dict[str, list[SwitchMessage]] = {}
        self.audit_events: dict[str, list[AuditEvent]] = {}
        self.ledger_entries: dict[str, SimulatedLedgerEntry] = {}
        self.passports: dict[str, EvidencePassport] = {}
        self.timeline = CaseTimelineService()
        self._restore_repository()

    def _restore_repository(self) -> None:
        if self.repository is None:
            return
        cases = self.repository.list_cases()
        for case in cases:
            self.cases[case.case_id] = case
            passport = self.repository.get_passport(case.case_id)
            if passport:
                self.passports[case.case_id] = passport
                self.audit_events[case.case_id] = list(passport.audit_events)
                self.ledger_entries[case.case_id] = (
                    passport.simulated_ledger_result
                    if passport.simulated_ledger_result
                    else None
                )
                self.checks[case.case_id] = FixtureCheckResult.model_validate(
                    passport.check_results
                )
            else:
                self.audit_events[case.case_id] = []
            self.messages[case.case_id] = self.repository.list_messages(
                case.case_id, case.room_id
            )
        self.timeline.restore(self.repository.list_all_timeline())

    def start_case(
        self, intake_message: SwitchMessage, require_posted: bool = True
    ) -> BursarWorkflowResult:
        if intake_message.message_type != MessageType.INVOICE_INTAKE:
            raise ValueError("case intake requires an invoice_intake message")
        if intake_message.sender_type.value == "agent":
            raise PermissionError("agents cannot submit case intake")
        if require_posted and not any(
            message.message_id == intake_message.message_id
            for message in self.adapter.list_case_messages(
                intake_message.room_id, intake_message.case.case_id
            )
        ):
            raise ValueError(
                "case intake message must already be posted in its Switch room"
            )
        case_id = intake_message.case.case_id
        if case_id in self.cases:
            raise ValueError(f"case already exists: {case_id}")

        intake = InvoiceIntake.model_validate(intake_message.payload)
        if any(reference.case_id != case_id for reference in intake.evidence):
            raise ValueError("evidence reference belongs to another case")
        checks = run_fixture_checks(intake)
        case = BursarCase(
            case_id=case_id,
            requester_id=intake_message.sender_id,
            room_id=intake_message.room_id,
            intake_message_id=intake_message.message_id,
            vendor_name=intake.vendor_name,
            invoice_number=intake.invoice_number,
            total=intake.total,
            currency=intake.currency,
            status=CaseStatus(checks.current_status),
        )
        self.cases[case_id] = case
        self.checks[case_id] = checks
        self.audit_events[case_id] = []
        self._persist_message(intake_message)
        self._append_timeline(
            case_id,
            "case_created",
            intake_message.sender_id,
            {"intake_message_id": intake_message.message_id},
        )
        posted = [
            self._post_ack(case),
            *self._post_findings(case, checks),
            self._post_decision_request(case, checks, intake),
        ]
        self.messages[case_id] = posted
        for message in posted:
            self._persist_message(message)
            self._append_timeline(
                case_id,
                "message_posted",
                message.sender_id,
                {
                    "message_id": message.message_id,
                    "message_type": message.message_type.value,
                },
            )
        passport = self._build_passport(case, intake, checks)
        self.passports[case_id] = passport
        self._persist_case_state(case_id)
        return BursarWorkflowResult(
            case=case, checks=checks, messages=posted, evidence_passport=passport
        )

    def run_scenario(self, fixture):
        from app.bursar.scenarios import evaluate_scenario

        room = self.adapter.create_room(f"bursar-{fixture.name}")
        evaluation = evaluate_scenario(fixture, room.room_id)
        posted_intake = self.adapter.post_message(evaluation.intake_message)
        initial = self.start_case(posted_intake)
        if initial.case.status.value != fixture.expected.case_status:
            raise AssertionError(f"scenario case status mismatch: {fixture.name}")
        if self.agent_provider is not None:
            self.run_extraction_agent(fixture.case_id)
        command = (
            evaluation.fixture.expected.decision_action
            + " "
            + evaluation.fixture.case_id
        )
        if evaluation.fixture.expected.decision_reason:
            command += " " + evaluation.fixture.expected.decision_reason
        return self.decide(command, "finance-fixture"), evaluation

    def run_extraction_agent(
        self,
        case_id: str,
        invoice_text: str = "",
        provider: AgentProvider | None = None,
    ) -> BursarWorkflowResult:
        case = self.cases.get(case_id)
        if case is None:
            raise ValueError(f"unknown case: {case_id}")
        active_provider = provider or self.agent_provider
        if active_provider is None:
            raise ValueError("no extraction agent provider configured")
        passport = self.passports.get(case_id)
        references = passport.evidence_references if passport else []
        request = AgentExtractionInput(
            case_id=case_id,
            invoice_text=invoice_text,
            evidence_locations=[
                {
                    "evidence_id": reference.evidence_id,
                    "file_name": reference.file_name,
                    "source_location": reference.source_location or reference.file_name,
                }
                for reference in references
            ],
        )
        extraction = active_provider.extract_invoice(request)
        message = SwitchMessage(
            room_id=case.room_id or "",
            case=CaseCorrelation(case_id=case_id),
            message_type=MessageType.EXTRACTION_FINDING,
            sender_type="agent",
            sender_id="intake-extraction-agent",
            agent_role=AgentRole.INTAKE_EXTRACTION_AGENT,
            payload=extraction.model_dump(mode="json"),
            timestamp=utc_now(),
        )
        posted = self._post(message)
        self.messages[case_id].append(posted)
        self._persist_message(posted)
        self._append_timeline(
            case_id,
            "message_posted",
            posted.sender_id,
            {
                "message_id": posted.message_id,
                "message_type": posted.message_type.value,
            },
        )
        finding = AgentFinding(
            finding_id=f"{case_id}-intake-extraction-agent",
            agent_name="intake_extraction_agent",
            finding_type="intake_extraction",
            status=extraction.mode,
            explanation=extraction.summary,
            confidence=extraction.confidence,
            evidence=references,
        )
        updated_passport = self.passports[case_id].model_copy(deep=True)
        updated_passport.agent_findings = [
            existing
            for existing in updated_passport.agent_findings
            if existing.finding_id != finding.finding_id
        ] + [finding]
        self.passports[case_id] = updated_passport
        self._persist_case_state(case_id)
        return self._current_result(case_id)

    def decide(
        self,
        command: str,
        actor_id: str,
        actor_type: str = "human",
        verification: dict | None = None,
    ) -> BursarWorkflowResult:
        parsed = self.adapter.parse_human_command(command, actor_id, actor_type)
        case = self.cases.get(parsed.case_id)
        if case is None:
            raise ValueError(f"unknown case: {parsed.case_id}")
        if parsed.action == "approve" and case.status in {
            CaseStatus.BLOCKED,
            CaseStatus.NEEDS_EVIDENCE,
        }:
            raise ValueError(
                "blocked or incomplete cases require clarification or override"
            )

        candidate_verification = verification or parsed.verification
        if parsed.action in {"approve", "override"}:
            if candidate_verification is None and isinstance(
                self.adapter, LocalFixtureSwitchAdapter
            ):
                candidate_verification = {
                    "vendor_name": case.vendor_name,
                    "invoice_number": case.invoice_number,
                    "total": str(case.total) if case.total is not None else None,
                    "currency": case.currency,
                    "reviewer_note": "Local fixture verification.",
                    "evidence_references": [f"case:{case.case_id}"],
                }
            candidate_verification = {
                **(candidate_verification or {}),
                "reviewer_id": actor_id,
            }
            valid, reason = validate_human_verification(
                candidate_verification,
                {
                    "vendor_name": case.vendor_name,
                    "invoice_number": case.invoice_number,
                    "total": str(case.total) if case.total is not None else None,
                    "currency": case.currency,
                },
            )
            if not valid:
                raise ValueError(f"human verification failed: {reason}")
            corrected_case = case.model_copy(
                update={
                    field: candidate_verification[field]
                    if field != "total"
                    else Decimal(str(candidate_verification[field]))
                    for field in (
                        "vendor_name",
                        "invoice_number",
                        "total",
                        "currency",
                    )
                }
            )
        else:
            corrected_case = case

        decision = HumanDecision(
            action=parsed.action,
            actor_id=parsed.actor_id,
            reason=parsed.reason,
            verification=candidate_verification,
        )
        verification_event = None
        if candidate_verification is not None and parsed.action in {
            "approve",
            "override",
        }:
            verification_event = AuditEvent(
                event_id=str(uuid4()),
                case_id=case.case_id,
                event_type="human_verification",
                actor_id=actor_id,
                actor_type="human",
                payload={
                    "original_fields": {
                        field: (
                            str(getattr(case, field))
                            if field == "total" and getattr(case, field) is not None
                            else getattr(case, field)
                        )
                        for field in (
                            "vendor_name",
                            "invoice_number",
                            "total",
                            "currency",
                        )
                    },
                    "corrected_fields": {
                        field: candidate_verification.get(field)
                        for field in (
                            "vendor_name",
                            "invoice_number",
                            "total",
                            "currency",
                        )
                    },
                    "correction_reason": candidate_verification.get("correction_reason"),
                    "evidence_references": candidate_verification.get(
                        "evidence_references", []
                    ),
                },
                occurred_at=decision.occurred_at,
            )
            self.audit_events[case.case_id].append(verification_event)
            if self.repository:
                self.repository.save_audit_event(verification_event)
        updated_case, event = apply_human_decision(corrected_case, decision)
        self.cases[case.case_id] = updated_case
        self.audit_events[case.case_id].append(event)
        self._append_timeline(
            case.case_id, "human_decision", event.actor_id, event.payload
        )
        if self.repository:
            self.repository.save_decision(decision, case.case_id)
            self.repository.save_audit_event(event)
            self.repository.save_case(updated_case)
        recorded = self._post_decision_recorded(updated_case, decision)
        self.messages[case.case_id].append(recorded)
        self._persist_message(recorded)
        self._append_timeline(
            case.case_id,
            "message_posted",
            recorded.sender_id,
            {
                "message_id": recorded.message_id,
                "message_type": recorded.message_type.value,
            },
        )
        ledger_entry = None
        if parsed.action in {"approve", "override"}:
            ledger_entry = create_simulated_ledger_entry(
                updated_case, self.audit_events[case.case_id]
            )
            self.ledger_entries[case.case_id] = ledger_entry
            ledger_message = self._post_ledger_result(updated_case, ledger_entry)
            self.messages[case.case_id].append(ledger_message)
            if self.repository:
                self.repository.save_ledger_entry(ledger_entry)
            self._append_timeline(
                case.case_id,
                "ledger_created",
                ledger_entry.approved_by,
                {"entry_id": ledger_entry.entry_id},
            )
            self._persist_message(ledger_message)
            self._append_timeline(
                case.case_id,
                "message_posted",
                ledger_message.sender_id,
                {
                    "message_id": ledger_message.message_id,
                    "message_type": ledger_message.message_type.value,
                },
            )
        passport = self._build_passport(
            updated_case, None, self.checks[case.case_id], decision, ledger_entry
        )
        self.passports[case.case_id] = passport
        self._persist_case_state(case.case_id)
        return BursarWorkflowResult(
            case=updated_case,
            checks=self.checks[case.case_id],
            messages=list(self.messages[case.case_id]),
            audit_events=list(self.audit_events[case.case_id]),
            ledger_entry=ledger_entry,
            evidence_passport=passport,
        )

    def _current_result(self, case_id: str) -> BursarWorkflowResult:
        return BursarWorkflowResult(
            case=self.cases[case_id],
            checks=self.checks[case_id],
            messages=list(self.messages[case_id]),
            audit_events=list(self.audit_events[case_id]),
            ledger_entry=self.ledger_entries.get(case_id),
            evidence_passport=self.passports[case_id],
        )

    def list_case_messages(self, case_id: str) -> list[SwitchMessage]:
        case = self.cases.get(case_id)
        if case is None or case.room_id is None:
            raise ValueError(f"unknown case: {case_id}")
        return self.adapter.list_case_messages(case.room_id, case_id)

    def timeline_for_case(self, case_id: str):
        return self.timeline.for_case(case_id)

    def _build_passport(
        self,
        case: BursarCase,
        intake: InvoiceIntake | None,
        checks: FixtureCheckResult,
        decision: HumanDecision | None = None,
        ledger_entry: SimulatedLedgerEntry | None = None,
    ) -> EvidencePassport:
        previous = self.passports.get(case.case_id)
        references = (
            intake.evidence
            if intake is not None
            else (previous.evidence_references if previous else [])
        )
        findings = [
            AgentFinding(
                finding_id=f"{case.case_id}-{finding.finding_type}",
                agent_name=finding.finding_type,
                finding_type=finding.finding_type,
                status=finding.status,
                explanation=finding.explanation,
                confidence=1.0,
                evidence=references,
            )
            for finding in [
                checks.extraction,
                checks.duplicate,
                checks.evidence,
                checks.policy,
                checks.risk,
            ]
        ]
        if previous:
            findings.extend(
                finding
                for finding in previous.agent_findings
                if finding.finding_type == "intake_extraction"
            )
        return EvidencePassport(
            case_id=case.case_id,
            extracted_invoice_fields={
                "vendor_name": case.vendor_name,
                "invoice_number": case.invoice_number,
                "total": case.total,
                "currency": case.currency,
            },
            evidence_references=references,
            check_results=checks.model_dump(mode="json"),
            agent_findings=findings,
            human_decision=decision or (previous.human_decision if previous else None),
            audit_events=list(self.audit_events.get(case.case_id, [])),
            simulated_ledger_result=ledger_entry
            or (previous.simulated_ledger_result if previous else None),
        )

    def _post(self, message: SwitchMessage) -> SwitchMessage:
        return self.adapter.post_message(message)

    def _persist_message(self, message: SwitchMessage) -> None:
        if self.repository:
            self.repository.save_message(message)

    def _append_timeline(
        self, case_id: str, event_type: str, actor_id: str, payload: dict
    ) -> None:
        event = self.timeline.append(case_id, event_type, actor_id, payload)
        if self.repository:
            self.repository.save_timeline_event(event)

    def _persist_case_state(self, case_id: str) -> None:
        if not self.repository:
            return
        self.repository.save_case(self.cases[case_id])
        self.repository.save_passport(self.passports[case_id])

    def _post_ack(self, case: BursarCase) -> SwitchMessage:
        payload = IntakeAcknowledgementPayload(
            case_id=case.case_id,
            status="received",
            message="Invoice intake received; deterministic fixture checks started.",
            vendor_name=case.vendor_name,
            invoice_number=case.invoice_number,
            amount=str(case.total),
            currency=case.currency,
        )
        return self._post(
            self._agent_message(
                case,
                MessageType.INTAKE_ACKNOWLEDGEMENT,
                AgentRole.INTAKE_AGENT,
                payload,
            )
        )

    def _post_findings(
        self, case: BursarCase, checks: FixtureCheckResult
    ) -> list[SwitchMessage]:
        findings = [
            checks.extraction,
            checks.duplicate,
            checks.evidence,
            checks.policy,
            checks.risk,
        ]
        roles = [
            AgentRole.EXTRACTION_AGENT,
            AgentRole.DUPLICATE_AGENT,
            AgentRole.EVIDENCE_AGENT,
            AgentRole.POLICY_AGENT,
            AgentRole.RISK_AGENT,
        ]
        types = [
            MessageType.EXTRACTION_FINDING,
            MessageType.DUPLICATE_FINDING,
            MessageType.EVIDENCE_FINDING,
            MessageType.POLICY_FINDING,
            MessageType.RISK_SUMMARY,
        ]
        return [
            self._post(
                self._agent_message(
                    case,
                    message_type,
                    role,
                    FindingPayload(
                        case_id=case.case_id,
                        finding_type=finding.finding_type,
                        status=finding.status,
                        explanation=finding.explanation,
                        evidence=finding.evidence,
                        vendor_name=case.vendor_name,
                        invoice_number=case.invoice_number,
                        amount=str(case.total),
                        currency=case.currency,
                    ),
                )
            )
            for finding, role, message_type in zip(findings, roles, types)
        ]

    def _post_decision_request(
        self, case: BursarCase, checks: FixtureCheckResult, intake: InvoiceIntake
    ) -> SwitchMessage:
        findings = [
            FindingPayload(
                case_id=case.case_id,
                finding_type=finding.finding_type,
                status=finding.status,
                explanation=finding.explanation,
                evidence=finding.evidence,
            )
            for finding in [
                checks.extraction,
                checks.duplicate,
                checks.evidence,
                checks.policy,
                checks.risk,
            ]
        ]
        payload = DecisionRequestPayload(
            case_id=case.case_id,
            current_status=case.status.value,
            findings=findings,
            evidence=[
                reference.model_dump(mode="json") for reference in intake.evidence
            ],
            allowed_actions=["approve", "reject", "request_clarification", "override"],
            vendor_name=case.vendor_name,
            invoice_number=case.invoice_number,
            amount=str(case.total),
            currency=case.currency,
        )
        return self._post(
            SwitchMessage(
                room_id=case.room_id or "",
                case=CaseCorrelation(case_id=case.case_id),
                message_type=MessageType.HUMAN_DECISION_REQUEST,
                sender_type="system",
                sender_id="bursar-coordinator",
                payload=payload.model_dump(mode="json"),
                timestamp=utc_now(),
            )
        )

    def _post_decision_recorded(
        self, case: BursarCase, decision: HumanDecision
    ) -> SwitchMessage:
        payload = DecisionRecordedPayload(
            case_id=case.case_id,
            action=decision.action.value,
            actor_id=decision.actor_id,
            reason=decision.reason,
            status=case.status.value,
        )
        return self._post(
            SwitchMessage(
                room_id=case.room_id or "",
                case=CaseCorrelation(case_id=case.case_id),
                message_type=MessageType.HUMAN_DECISION_RECORDED,
                sender_type="system",
                sender_id="bursar-coordinator",
                payload=payload.model_dump(mode="json"),
                timestamp=utc_now(),
            )
        )

    def _post_ledger_result(
        self, case: BursarCase, entry: SimulatedLedgerEntry
    ) -> SwitchMessage:
        payload = LedgerResultPayload(
            case_id=case.case_id,
            status="created",
            entry_id=entry.entry_id,
            amount=str(entry.amount),
            currency=entry.currency,
            approved_by=entry.approved_by,
        )
        return self._post(
            SwitchMessage(
                room_id=case.room_id or "",
                case=CaseCorrelation(case_id=case.case_id),
                message_type=MessageType.LEDGER_RESULT,
                sender_type="system",
                sender_id="bursar-coordinator",
                payload=payload.model_dump(mode="json"),
                timestamp=utc_now(),
            )
        )

    def _agent_message(
        self,
        case: BursarCase,
        message_type: MessageType,
        role: AgentRole,
        payload: BaseModel,
    ) -> SwitchMessage:
        return SwitchMessage(
            room_id=case.room_id or "",
            case=CaseCorrelation(case_id=case.case_id),
            message_type=message_type,
            sender_type="agent",
            sender_id=role.value,
            agent_role=role,
            payload=payload.model_dump(mode="json"),
            timestamp=utc_now(),
        )
