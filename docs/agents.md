# NyayaSetu — Agent Documentation

## Overview

NyayaSetu uses **9 AI agents** organised across **3 team members**.
Each agent handles a distinct aspect of the legal assistance workflow.
All agents share a common `CaseState` and return a standardised `AgentResult`.

---

## Member 1 — Case Understanding, Verification & Screening

### Agent 1: Universal Intake Agent
**Owner:** Member 1  
**File:** `ai-service/app/agents/member1/intake_agent.py`

**Purpose:** Convert raw user input (text, voice transcript, image, PDF, FIR, court order, etc.) into structured case information.

**Supported Input Types:**
- Plain text description
- Voice-transcribed text
- Images (scanned documents)
- PDF documents
- FIR copies
- Court orders
- Rental agreements
- Invoices
- Employment documents
- RTI documents
- CNR numbers

**Supported Workflows:** CITIZEN, UNDERTRIAL

**Citizen Output (example):**
```
workflow_type, case_category, problem_description,
amount, important_dates, documents,
extracted_facts, missing_information
```

**Undertrial Output (example):**
```
cnr, fir_number, court, district, case_type,
acts_sections, important_dates,
available_custody_information, missing_information
```

**Key Rule:** Never invent missing information. Unknown fields remain `null` or listed in `missing_information`.

---

### Agent 2: Legal Reasoning & Case Verification Agent
**Owner:** Member 1  
**File:** `ai-service/app/agents/member1/legal_reasoning_verification_agent.py`

**Purpose:** Validate and reason about a case using verified legal information.

**Citizen Mode Responsibilities:**
- Classify supported legal issue
- Determine required legal information
- Retrieve verified legal material
- Identify possible legal/grievance route
- Identify missing facts
- Provide source-grounded reasoning

**Undertrial Mode Responsibilities:**
- Validate CNR format
- Retrieve case information through `CaseDataProvider`
- Compare provided vs retrieved information
- Verify FIR, court, case status, hearing, custody information
- Identify discrepancies and missing information

**Key Rule:** Uses `CaseDataProvider` abstraction — never scrapes government websites or bypasses CAPTCHAs.

---

### Agent 3: Risk & Legal Eligibility Agent
**Owner:** Member 1  
**File:** `ai-service/app/agents/member1/risk_eligibility_agent.py`

**Purpose:** Identify legal risks in documents and evaluate eligibility for legal review.

**Citizen Mode — Document Health Check:**
- Analyses: rental agreements, employment agreements, service contracts
- Identifies: concerning clauses, ambiguous terms, unusual penalties, missing terms, one-sided conditions
- Explains WHY each clause was flagged
- Does NOT declare "This contract is illegal"

**Undertrial Mode — Legal Review Screening:**
- Evaluates verified case information using defined legal-review rules
- Possible outputs:
  - `LEGAL_REVIEW_REQUIRED`
  - `MORE_INFORMATION_REQUIRED`
  - `NO_CURRENT_AUTOMATED_FLAG`
  - `HUMAN_REVIEW_REQUIRED`
- Never outputs: `BAIL_GRANTED` or `BAIL_DENIED`

---

## Member 2 — Legal Intelligence & Preparation

### Agent 4: Legal Research & Precedent Agent
**Owner:** Member 2  
**File:** `ai-service/app/agents/member2/legal_research_agent.py`

**Purpose:** Retrieve verified legal material relevant to the case.

**Sources (from knowledge layer):**
- Laws and legal provisions
- Judgments and precedents
- Legal guidance documents
- Legal-aid information

**Future RAG Architecture:**
```
Case
↓
Search Query Generation
↓
ChromaDB Vector Search
↓
Relevant Legal Sources
↓
Gemini Summarisation
↓
Source-Grounded Summary
```

**Result Metadata:**
```
source_name, document_title, court, date,
citation/reference, retrieved_text, relevance
```

**Key Rule:** Never invent a judgment. If no verified source found, return insufficient-sources result.

---

### Agent 5: Priority & Action Intelligence Agent
**Owner:** Member 2  
**File:** `ai-service/app/agents/member2/priority_action_agent.py`

**Purpose:** Determine case urgency, readiness, and recommended next actions.

**Citizen Mode Output:**
```
priority: HIGH | MEDIUM | LOW
case_readiness: COMPLETE | PARTIAL | INCOMPLETE
recommended_actions: [...]
reasons: [...]
```

**Undertrial Mode Priority Factors:**
- Verified custody duration
- Legal-review indicators
- Upcoming hearings
- Missing critical information
- Case status and urgency rules

**Key Rule:** Every priority result must explain WHY. Never fabricate probabilities (e.g., "73% chance of winning").

---

### Agent 6: Smart Auto-Draft Agent
**Owner:** Member 2  
**File:** `ai-service/app/agents/member2/auto_draft_agent.py`

**Purpose:** Generate legal draft documents based on verified case facts and legal sources.

**Citizen Mode Drafts:**
- Complaint letters
- Consumer complaints
- RTI-related drafts
- Legal notice drafts
- Representations
- Follow-up letters

**Undertrial Mode Drafts:**
- Case briefs
- Legal-aid summaries
- Representations
- Lawyer review packages

**Key Rule:** Every formal draft must include:
> *"AI-generated draft. Human/legal review required before formal use."*

---

## Member 3 — Action, Tracking & Communication

### Agent 7: Legal Aid & Authority Matching Agent
**Owner:** Member 3  
**File:** `ai-service/app/agents/member3/legal_aid_matching_agent.py`

**Purpose:** Identify the appropriate legal-aid organisation or grievance authority.

**Matching Factors:**
- Location and district
- Case category
- Problem category
- Legal-aid need
- Workflow type (CITIZEN / UNDERTRIAL)

**Possible Routes:**
- DLSA (District Legal Services Authority)
- TLSC (Taluk Legal Services Committee)
- SLSA (State Legal Services Authority)
- Relevant grievance authority
- Other configured legal-aid resources

**Key Rule:** Never claim "A lawyer has officially been appointed" unless a real authorised system confirms it.

---

### Agent 8: Escalation & Tracking Agent
**Owner:** Member 3  
**File:** `ai-service/app/agents/member3/escalation_tracking_agent.py`

**Purpose:** Maintain case state, track deadlines, and generate follow-up / escalation events.

**Citizen Workflow States:**
```
CASE_CREATED → ANALYSED → DRAFT_PREPARED → SUBMITTED
→ WAITING → FOLLOW_UP_DUE → ESCALATION_RECOMMENDED → RESOLVED
```

**Undertrial Workflow States:**
```
CASE_CREATED → VERIFIED → LEGAL_REVIEW → LEGAL_AID_ROUTED
→ ADVOCATE_REVIEW → APPLICATION_PREPARED → HEARING → ORDER → NEXT_ACTION
```

**Responsibilities:**
- Track case state and deadlines
- Compare previous vs new status
- Detect status changes
- Generate follow-up events
- Trigger communication events

---

### Agent 9: Explainability & Communication Agent
**Owner:** Member 3  
**File:** `ai-service/app/agents/member3/explainability_communication_agent.py`

**Purpose:** Explain AI reasoning to users and send notifications through configured channels.

**Explainability Responsibilities:**
- Why was this legal route suggested?
- Why was this clause flagged?
- Why is legal review required?
- Why is this case high priority?
- What information is missing?
- What verified sources were used?
- Which agent produced each result?

**Communication Channels (future):**
- Web dashboard
- SMS
- Normal phone call
- Voice response

**Key Rule:** Uses provider abstraction for communication channels — no direct Exotel dependency in agent code.

---

## Workflow Orchestrator (NOT an agent)

**File:** `ai-service/app/orchestrator/workflow_router.py`

Determines:
1. Which workflow is required (CITIZEN / UNDERTRIAL)
2. Which agents execute
3. In what order
4. When human review gates apply

**Example Sequences:**
```
Contract Health Check:      1 → 2 → 3 → 9
Full Citizen Dispute:       1 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → 9
Undertrial Support:         1 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → 9
```

---

## Shared Contracts

See `docs/api-contracts.md` and:
- `ai-service/app/schemas/case_state.py`
- `ai-service/app/schemas/agent_result.py`
