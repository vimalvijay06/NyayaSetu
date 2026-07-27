"""
WORKFLOW ORCHESTRATOR
=====================
File: ai-service/app/orchestrator/workflow_router.py

IMPORTANT:
The workflow orchestrator is infrastructure. It is NOT Agent 10.

Responsibilities:
1. Determine required workflow (CITIZEN / UNDERTRIAL)
2. Determine which agents need to execute
3. In what order
4. Enforce human-in-the-loop review stops

Design note:
This router is designed as a placeholder so LangGraph multi-agent graph orchestration
can be introduced seamlessly in a later phase.
"""

from typing import List, Tuple
from app.agents.member1.intake_agent import IntakeAgent
from app.agents.member1.legal_reasoning_verification_agent import LegalReasoningVerificationAgent
from app.agents.member1.risk_eligibility_agent import RiskEligibilityAgent
from app.agents.member2.legal_research_agent import LegalResearchAgent
from app.agents.member2.priority_action_agent import PriorityActionAgent
from app.agents.member2.auto_draft_agent import AutoDraftAgent
from app.agents.member3.legal_aid_matching_agent import LegalAidMatchingAgent
from app.agents.member3.escalation_tracking_agent import EscalationTrackingAgent
from app.agents.member3.explainability_communication_agent import ExplainabilityCommunicationAgent
from app.schemas.agent_result import AgentResult
from app.schemas.case_state import CaseState


class WorkflowRouter:
    """
    Multi-Agent Workflow Orchestrator.
    Executes agents in sequence or graph topology, stopping if human review is required.
    """

    def __init__(self):
        self.intake_agent = IntakeAgent()
        self.legal_reasoning_agent = LegalReasoningVerificationAgent()
        self.risk_agent = RiskEligibilityAgent()
        self.research_agent = LegalResearchAgent()
        self.priority_agent = PriorityActionAgent()
        self.draft_agent = AutoDraftAgent()
        self.legal_aid_agent = LegalAidMatchingAgent()
        self.tracking_agent = EscalationTrackingAgent()
        self.communication_agent = ExplainabilityCommunicationAgent()

    async def execute_full_pipeline(self, case_state: CaseState) -> Tuple[List[AgentResult], CaseState]:
        """
        Execute the complete multi-agent pipeline sequentially:
        Agent 1 -> Agent 2 -> Agent 3 -> Agent 4 -> Agent 5 -> Agent 6 -> Agent 7 -> Agent 8 -> Agent 9

        Stops early if any agent flags human_review_required = True.
        """
        results: List[AgentResult] = []
        current_state = case_state.model_copy(deep=True)

        pipeline = [
            self.intake_agent,
            self.legal_reasoning_agent,
            self.risk_agent,
            self.research_agent,
            self.priority_agent,
            self.draft_agent,
            self.legal_aid_agent,
            self.tracking_agent,
            self.communication_agent,
        ]

        for agent in pipeline:
            result, updated_state = await agent.process(current_state)
            results.append(result)
            current_state = updated_state

            # Human-in-the-loop gate
            if result.human_review_required or current_state.human_review_required:
                current_state.human_review_required = True
                # Break execution pipeline to await human input
                break

        return results, current_state
