"""
NyayaSetu AI Service — Member 1 Orchestrator
==============================================
Automated state-machine orchestrator for Member 1 agents:
Agent 1 (Intake) → Agent 2 (Reasoning & Verification) → Agent 3 (Risk & Eligibility).

Supports state transitions, eCourts CAPTCHA pause, and automated resumption.
"""

from typing import List, Tuple, Optional
from uuid import uuid4
from datetime import datetime

from app.core.enums import Member1WorkflowState, WorkflowType, AgentStatus, InputType
from app.agents.member1.intake_agent import IntakeAgent
from app.agents.member1.legal_reasoning_verification_agent import LegalReasoningVerificationAgent
from app.agents.member1.risk_eligibility_agent import RiskLegalEligibilityAgent
from app.schemas.case_state import CaseState
from app.schemas.agent_result import AgentResult
from app.schemas.member1_schemas import Member1ProcessRequest, Member1Result, WorkflowStatusResponse
from app.services.workflow_state_store import WorkflowStateStore
from app.services.case_data_service import CaseDataService


class Member1Orchestrator:
    """
    Automated Member 1 Orchestrator.
    Manages workflow state machine and automatic agent handoffs.
    """

    def __init__(
        self,
        intake_agent: Optional[IntakeAgent] = None,
        legal_reasoning_agent: Optional[LegalReasoningVerificationAgent] = None,
        risk_agent: Optional[RiskLegalEligibilityAgent] = None,
        state_store: Optional[WorkflowStateStore] = None,
    ):
        self.intake_agent = intake_agent or IntakeAgent()
        self.legal_reasoning_agent = legal_reasoning_agent or LegalReasoningVerificationAgent()
        self.risk_agent = risk_agent or RiskLegalEligibilityAgent()
        self.state_store = state_store or WorkflowStateStore()

    async def process_workflow(
        self,
        request: Member1ProcessRequest
    ) -> Member1Result:
        """
        Main entry point. Runs Agent 1 -> Agent 2 -> Agent 3 state machine.
        """
        workflow_id = request.workflow_id or f"wf-{str(uuid4())[:8]}"
        completed_agents: List[str] = []
        agent_results: List[AgentResult] = []

        # 1. State: RECEIVED -> INTAKE_PROCESSING
        current_state_enum = Member1WorkflowState.INTAKE_PROCESSING

        # Run Agent 1
        res1, case_state = await self.intake_agent.process_text(
            text=request.text or "",
            language=request.language,
            user_cnr=request.user_cnr,
            input_type=request.input_type
        )
        agent_results.append(res1)
        completed_agents.append(res1.agent_name)

        if res1.status == AgentStatus.FAILED:
            status_resp = WorkflowStatusResponse(
                workflow_id=workflow_id,
                case_id=case_state.case_id if case_state else "UNKNOWN",
                state=Member1WorkflowState.FAILED_FINAL,
                workflow_type=WorkflowType.UNKNOWN,
                completed_agents=completed_agents,
                human_action_required=False,
                errors=res1.errors or ["INTAKE_FAILED"],
                case_state=case_state,
                agent_results=agent_results
            )
            self.state_store.save_workflow(status_resp)
            return Member1Result(
                workflow_id=workflow_id,
                case_id=case_state.case_id if case_state else "UNKNOWN",
                workflow_type=WorkflowType.UNKNOWN,
                current_state=Member1WorkflowState.FAILED_FINAL,
                completed_agents=completed_agents,
                human_action_required=False,
                next_action="Review raw user input.",
                agent_results=agent_results,
                case_state=case_state
            )

        current_state_enum = Member1WorkflowState.INTAKE_COMPLETE

        # 2. State: CASE_DATA_LOOKUP / LEGAL_REASONING_PROCESSING (Agent 2)
        # Check if eCourts human action is required (Undertrial with public provider)
        if case_state.workflow_type == WorkflowType.UNDERTRIAL and case_state.cnr:
            # Check provider status before Agent 2
            data_service = getattr(self.legal_reasoning_agent, "case_data_service", CaseDataService())
            record = await data_service.get_case_by_cnr(case_state.cnr)
            
            if record and record.get("requires_human_action"):
                # Pause execution for eCourts CAPTCHA human action
                current_state_enum = Member1WorkflowState.ECOURTS_HUMAN_ACTION_REQUIRED
                status_resp = WorkflowStatusResponse(
                    workflow_id=workflow_id,
                    case_id=case_state.case_id,
                    state=current_state_enum,
                    workflow_type=case_state.workflow_type,
                    completed_agents=completed_agents,
                    human_action_required=True,
                    waiting_reason="ECOURTS_CAPTCHA_REQUIRED",
                    case_state=case_state,
                    agent_results=agent_results
                )
                self.state_store.save_workflow(status_resp)
                return Member1Result(
                    workflow_id=workflow_id,
                    case_id=case_state.case_id,
                    workflow_type=case_state.workflow_type,
                    current_state=current_state_enum,
                    completed_agents=completed_agents,
                    human_action_required=True,
                    next_action="Complete manual eCourts CAPTCHA and import official result via POST /api/agent2/cnr/import.",
                    agent_results=agent_results,
                    case_state=case_state
                )

        current_state_enum = Member1WorkflowState.LEGAL_REASONING_PROCESSING
        res2, case_state2 = await self.legal_reasoning_agent.process(case_state)
        agent_results.append(res2)
        completed_agents.append(res2.agent_name)

        current_state_enum = Member1WorkflowState.LEGAL_REASONING_COMPLETE

        # 3. State: LEGAL_SCREENING_PROCESSING (Agent 3)
        current_state_enum = Member1WorkflowState.LEGAL_SCREENING_PROCESSING
        res3, case_state3 = await self.risk_agent.process(case_state2)
        agent_results.append(res3)
        completed_agents.append(res3.agent_name)

        final_state = Member1WorkflowState.MEMBER1_COMPLETE
        if case_state3.human_review_required or res3.human_review_required:
            final_state = Member1WorkflowState.HUMAN_REVIEW_REQUIRED

        status_resp = WorkflowStatusResponse(
            workflow_id=workflow_id,
            case_id=case_state3.case_id,
            state=final_state,
            workflow_type=case_state3.workflow_type,
            completed_agents=completed_agents,
            human_action_required=case_state3.human_review_required,
            case_state=case_state3,
            agent_results=agent_results
        )
        self.state_store.save_workflow(status_resp)

        return Member1Result(
            workflow_id=workflow_id,
            case_id=case_state3.case_id,
            workflow_type=case_state3.workflow_type,
            current_state=final_state,
            completed_agents=completed_agents,
            human_action_required=case_state3.human_review_required,
            next_action="Member 1 processing complete." if final_state == Member1WorkflowState.MEMBER1_COMPLETE else "Requires lawyer review.",
            agent_results=agent_results,
            case_state=case_state3
        )

    async def resume_workflow(
        self,
        workflow_id: str,
        imported_official_record: Optional[dict] = None
    ) -> Member1Result:
        """
        Resume a paused workflow after human action completion.
        """
        status_resp = self.state_store.get_workflow(workflow_id)
        if not status_resp or not status_resp.case_state:
            raise ValueError(f"Workflow '{workflow_id}' not found or invalid in store.")

        case_state = status_resp.case_state.model_copy(deep=True)
        completed_agents = list(status_resp.completed_agents)
        agent_results = list(status_resp.agent_results)

        if imported_official_record and case_state.cnr:
            # Register user-assisted result with provider
            from app.providers.case_data.user_assisted_provider import ECourtsUserAssistedProvider
            from app.schemas.case_data_schemas import CaseDataRecord
            from app.core.enums import CaseDataProvenance
            
            user_provider = ECourtsUserAssistedProvider()
            record_obj = CaseDataRecord(
                cnr=case_state.cnr,
                fir_number=imported_official_record.get("fir_number") or case_state.fir_number,
                court=imported_official_record.get("court") or case_state.court,
                district=imported_official_record.get("district") or case_state.district,
                case_status=imported_official_record.get("case_status", "PENDING"),
                acts_sections=imported_official_record.get("acts_sections") or case_state.acts_sections,
                provider="ecourts_user_assisted",
                source_authority="Official eCourts Portal (User Assisted Import)",
                source_status=CaseDataProvenance.OFFICIAL_USER_ASSISTED,
                is_mock=False
            )
            user_provider.register_imported_result(record_obj)
            self.legal_reasoning_agent.case_data_service.provider = user_provider

        # Resume Agent 2
        res2, case_state2 = await self.legal_reasoning_agent.process(case_state)
        agent_results.append(res2)
        completed_agents.append(res2.agent_name)

        # Resume Agent 3
        res3, case_state3 = await self.risk_agent.process(case_state2)
        agent_results.append(res3)
        completed_agents.append(res3.agent_name)

        final_state = Member1WorkflowState.MEMBER1_COMPLETE
        if case_state3.human_review_required or res3.human_review_required:
            final_state = Member1WorkflowState.HUMAN_REVIEW_REQUIRED

        res_status = WorkflowStatusResponse(
            workflow_id=workflow_id,
            case_id=case_state3.case_id,
            state=final_state,
            workflow_type=case_state3.workflow_type,
            completed_agents=completed_agents,
            human_action_required=case_state3.human_review_required,
            case_state=case_state3,
            agent_results=agent_results
        )
        self.state_store.save_workflow(res_status)

        return Member1Result(
            workflow_id=workflow_id,
            case_id=case_state3.case_id,
            workflow_type=case_state3.workflow_type,
            current_state=final_state,
            completed_agents=completed_agents,
            human_action_required=case_state3.human_review_required,
            next_action="Member 1 processing complete.",
            agent_results=agent_results,
            case_state=case_state3
        )
