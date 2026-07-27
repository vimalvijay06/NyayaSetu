import asyncio
from app.orchestrator.workflow_router import WorkflowRouter
from app.schemas.case_state import CaseState
from app.core.enums import WorkflowType, CaseCategory

async def test_all_agents():
    router = WorkflowRouter()
    
    # 1. Test Citizen Workflow
    citizen_state = CaseState(
        workflow_type=WorkflowType.CITIZEN,
        case_category=CaseCategory.RENTAL_DISPUTE,
        problem_description="My landlord has not returned my ₹20,000 security deposit after 60 days."
    )
    results, final_citizen_state = await router.execute_full_pipeline(citizen_state)
    print(f"Citizen Pipeline Executed. Total Agents run: {len(results)}")
    for r in results:
        print(f"  - {r.agent_name}: status={r.status}, human_review={r.human_review_required}")
    
    # 2. Test Undertrial Workflow
    undertrial_state = CaseState(
        workflow_type=WorkflowType.UNDERTRIAL,
        cnr="MHAH010012342023",
        court="District & Sessions Court, Pune"
    )
    u_results, final_undertrial_state = await router.execute_full_pipeline(undertrial_state)
    print(f"Undertrial Pipeline Executed. Total Agents run: {len(u_results)}")
    for r in u_results:
        print(f"  - {r.agent_name}: status={r.status}, human_review={r.human_review_required}")

if __name__ == "__main__":
    asyncio.run(test_all_agents())
