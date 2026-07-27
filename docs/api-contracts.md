# NyayaSetu — API Contracts

## Overview

All 9 agents communicate through two shared data contracts:
1. **CaseState** — the shared state that flows through the agent pipeline
2. **AgentResult** — the standardised response returned by every agent

These contracts allow each member to develop independently while ensuring interoperability.

---

## CaseState

**File:** `ai-service/app/schemas/case_state.py`

The `CaseState` is the central data structure that carries all case information through the agent pipeline.

### Key Fields

| Field | Type | Description |
|---|---|---|
| `case_id` | `str` | Unique case identifier |
| `workflow_type` | `WorkflowType` | `CITIZEN` or `UNDERTRIAL` |
| `user_id` | `str` | Authenticated user |
| `language` | `str` | User's preferred language |
| `input_type` | `InputType` | How input was provided (TEXT, VOICE, IMAGE, PDF, etc.) |
| `case_category` | `CaseCategory` | Classified legal category |
| `problem_description` | `str` | Raw problem description |
| `cnr` | `str` | Case Number Record (undertrial) |
| `fir_number` | `str` | FIR reference (undertrial) |
| `district` | `str` | District |
| `court` | `str` | Court name |
| `case_status` | `str` | Current case status |
| `documents` | `List[DocumentInfo]` | Uploaded document metadata |
| `extracted_facts` | `Dict` | Facts extracted by Agent 1 |
| `verified_facts` | `Dict` | Facts verified by Agent 2 |
| `discrepancies` | `List[str]` | Discrepancies found by Agent 2 |
| `missing_information` | `List[str]` | Information not yet available |
| `legal_sources` | `List[LegalSource]` | Retrieved legal material |
| `risk_flags` | `List[RiskFlag]` | Risks identified by Agent 3 |
| `legal_review_status` | `LegalReviewStatus` | Agent 3 output status |
| `precedents` | `List[Precedent]` | Retrieved by Agent 4 |
| `priority` | `PriorityLevel` | Agent 5 priority level |
| `priority_reasons` | `List[str]` | Explanation for priority |
| `case_readiness` | `CaseReadiness` | Agent 5 readiness assessment |
| `recommended_actions` | `List[str]` | Agent 5 recommended actions |
| `drafts` | `List[DraftDocument]` | Agent 6 generated drafts |
| `legal_aid_route` | `LegalAidRoute` | Agent 7 recommended route |
| `tracking_status` | `str` | Agent 8 current status |
| `timeline_events` | `List[TimelineEvent]` | Agent 8 timeline |
| `explanations` | `List[str]` | Agent 9 explanations |
| `notifications` | `List[Notification]` | Agent 9 notifications |
| `human_review_required` | `bool` | Whether human review is needed |
| `created_at` | `datetime` | Case creation time |
| `updated_at` | `datetime` | Last update time |

---

## AgentResult

**File:** `ai-service/app/schemas/agent_result.py`

Every agent returns a standardised `AgentResult`:

```python
class AgentResult(BaseModel):
    agent_name: str           # e.g. "intake_agent", "legal_reasoning_agent"
    case_id: str
    status: AgentStatus       # SUCCESS | PARTIAL | FAILED | HUMAN_REVIEW_REQUIRED
    data: Dict[str, Any]      # Agent-specific output data
    explanation: Optional[str]         # Human-readable explanation
    sources: Optional[List[LegalSource]]  # Legal sources used
    missing_information: Optional[List[str]]
    human_review_required: bool
    errors: Optional[List[str]]
    executed_at: datetime
```

### AgentStatus Values

| Status | Description |
|---|---|
| `SUCCESS` | Agent completed successfully with sufficient information |
| `PARTIAL` | Agent completed but with gaps; some information missing |
| `FAILED` | Agent encountered an unrecoverable error |
| `HUMAN_REVIEW_REQUIRED` | Insufficient confidence or high-risk scenario; halt for human |

---

## REST API Endpoints

All endpoints are hosted by the FastAPI AI Service.

| Method | Path | Agent | Description |
|---|---|---|---|
| `GET` | `/health` | — | Service health check |
| `POST` | `/api/intake` | Agent 1 | Process raw user input |
| `POST` | `/api/reasoning` | Agent 2 | Legal reasoning & verification |
| `POST` | `/api/risk` | Agent 3 | Risk & eligibility assessment |
| `POST` | `/api/research` | Agent 4 | Legal research & precedents |
| `POST` | `/api/priority` | Agent 5 | Priority & action analysis |
| `POST` | `/api/draft` | Agent 6 | Document drafting |
| `POST` | `/api/legal-aid` | Agent 7 | Legal aid matching |
| `POST` | `/api/tracking` | Agent 8 | Escalation & tracking |
| `POST` | `/api/communication` | Agent 9 | Explainability & notification |

### Standard Request Body

```json
{
  "case_state": { ... }
}
```

### Standard Response

```json
{
  "agent_result": {
    "agent_name": "intake_agent",
    "case_id": "...",
    "status": "SUCCESS",
    "data": { ... },
    "explanation": "...",
    "sources": [],
    "missing_information": [],
    "human_review_required": false,
    "errors": null,
    "executed_at": "2024-01-01T00:00:00Z"
  },
  "updated_case_state": { ... }
}
```

---

## Enum Reference

### WorkflowType
```
CITIZEN
UNDERTRIAL
```

### InputType
```
TEXT | VOICE_TEXT | IMAGE | PDF | FIR | COURT_ORDER
RENTAL_AGREEMENT | INVOICE | EMPLOYMENT_DOCUMENT
RTI_DOCUMENT | CNR | OTHER
```

### CaseCategory
```
RENTAL_DISPUTE | CONSUMER_DISPUTE | SALARY_PF_GRIEVANCE
RTI_ASSISTANCE | AGREEMENT_REVIEW | ELDERLY_SUPPORT
UNDERTRIAL_SUPPORT | OTHER
```

### LegalReviewStatus
```
LEGAL_REVIEW_REQUIRED | MORE_INFORMATION_REQUIRED
NO_CURRENT_AUTOMATED_FLAG | HUMAN_REVIEW_REQUIRED
```

### PriorityLevel
```
HIGH | MEDIUM | LOW
```

### CaseReadiness
```
COMPLETE | PARTIAL | INCOMPLETE
```

---

## Interoperability Rules

1. **Member 1** produces the initial `CaseState` (via Agent 1) and enriches it (via Agents 2, 3).
2. **Member 2** receives the enriched `CaseState` from Member 1 and adds legal sources, priority, and drafts.
3. **Member 3** receives the enriched `CaseState` from Member 2 and adds legal-aid routing, tracking, and communication.
4. Any change to `CaseState` or `AgentResult` schemas must be coordinated across all members before merging to `develop`.
