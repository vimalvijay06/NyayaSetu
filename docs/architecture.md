# NyayaSetu — System Architecture

## Overview

NyayaSetu is a multi-tier, multi-agent platform consisting of four primary layers:

```
User (Web / Voice / Phone / SMS)
        │
        ▼
   React Frontend (Vite)                    ← Port 5173
        │  (HTTP/REST via Axios)
        ▼
  Spring Boot Backend (Java 21)             ← Port 8080
   ├── Authentication (JWT / Spring Security)
   ├── Role-based access control (RBAC)
   ├── User management
   ├── Case lifecycle management
   ├── Document metadata management
   ├── PostgreSQL via Spring Data JPA
   └── Internal call → FastAPI AI Service
        │  (HTTP REST)
        ▼
  FastAPI AI Service (Python)               ← Port 8000
   ├── Workflow Orchestrator
   │    └── Determines workflow (CITIZEN / UNDERTRIAL)
   │    └── Sequences agents
   │    └── Applies human-in-the-loop gates
   │
   ├── Agent 1: Universal Intake
   ├── Agent 2: Legal Reasoning & Verification
   ├── Agent 3: Risk & Legal Eligibility
   ├── Agent 4: Legal Research & Precedent
   ├── Agent 5: Priority & Action Intelligence
   ├── Agent 6: Smart Auto-Draft
   ├── Agent 7: Legal Aid & Authority Matching
   ├── Agent 8: Escalation & Tracking
   └── Agent 9: Explainability & Communication
        │
        ├── PostgreSQL (structured data)         ← Port 5432
        ├── ChromaDB (vector search — future)
        ├── Gemini API (LLM — future)
        ├── Tesseract (OCR — future)
        └── Telephony / SMS Provider (future)
```

---

## Layer Details

### React Frontend (Vite)

- Single-page application
- Two primary entry paths: **Citizen Legal Assistance** and **Undertrial Support**
- Communicates with Spring Boot via REST (Axios)
- Future: Voice input, multilingual UI

### Spring Boot Backend (Java 21)

Responsibilities:
- JWT-based authentication and authorisation
- Role-based access (CITIZEN, LEGAL_AID_WORKER, FAMILY, ADMIN, LAWYER)
- User and case CRUD
- Document metadata storage
- Calling the FastAPI AI service for agent execution
- Storing agent results in PostgreSQL
- Notification management
- Audit logging

### FastAPI AI Service (Python)

Responsibilities:
- Expose agent endpoints
- Host all 9 AI agents
- Run the workflow orchestrator
- Integration with Gemini API (future)
- Integration with ChromaDB (future)
- OCR processing (future)
- Speech processing (future)

### PostgreSQL Database

Core tables (see `database/schema.sql`):
- `users`, `cases`, `documents`
- `case_facts`, `case_timeline`, `legal_analysis`
- `legal_sources`, `precedents`, `risk_flags`
- `drafts`, `legal_aid_routes`
- `tracking_events`, `family_contacts`
- `notifications`, `agent_logs`

### ChromaDB (Future)

- Vector storage for legal knowledge base
- Enables semantic search over laws, judgments, and legal guidance
- Powers the RAG pipeline in Agent 4

### Gemini API (Future)

- Primary LLM for legal reasoning, summarisation, and draft generation
- Called via `app/services/gemini_service.py`
- Abstracted so alternative LLMs can be substituted

### Telephony / SMS (Future)

- Normal phone access for users without smartphones
- SMS alerts for authorised family members
- Architecture:
  ```
  PHONE CALL → Telephony Provider (e.g. Exotel)
             → NyayaSetu Backend
             → AI Service
             → Voice Response
  ```

---

## Data Flow — Citizen Workflow Example

```
User submits complaint text
        │
        ▼
  Agent 1: Intake
  (Extracts: category, problem, amounts, dates, documents)
        │
        ▼
  Agent 2: Legal Reasoning
  (Classifies issue, retrieves legal provisions, identifies gaps)
        │
        ▼
  Agent 3: Risk & Eligibility
  (Flags risks in documents, determines legal-review need)
        │
        ▼
  Agent 4: Legal Research
  (Retrieves relevant laws, judgments from knowledge base)
        │
        ▼
  Agent 5: Priority & Action
  (Determines urgency, recommended next steps)
        │
        ▼
  Agent 6: Auto-Draft
  (Generates complaint letter / representation with legal review notice)
        │
        ▼
  Agent 7: Legal Aid Matching
  (Identifies DLSA / TLSC / grievance authority by location)
        │
        ▼
  Agent 8: Tracking
  (Sets timeline, deadlines, follow-up events)
        │
        ▼
  Agent 9: Communication
  (Explains results, sends notifications)
```

---

## Human-in-the-Loop Gates

The orchestrator applies human review gates when:
- Agent confidence is insufficient
- Conflicting facts are detected
- High-risk legal issues are identified
- Undertrial legal-review indicators are present
- Source verification fails

At these gates, processing pauses and a human (legal-aid worker or lawyer) must review before continuation.

---

## Provider Abstraction Pattern

All external integrations use a provider abstraction:

```python
class BaseCaseDataProvider(ABC):
    def get_case_by_cnr(self, cnr: str) -> Optional[dict]: ...

class MockCaseDataProvider(BaseCaseDataProvider):
    # Returns demo data during hackathon development
    ...

# Future: class ECourtsCaseDataProvider(BaseCaseDataProvider): ...
```

This pattern is used for:
- Case data (eCourts equivalent)
- Communication (telephony / SMS)
- Legal sources

---

## Security Considerations (Future)

- All API endpoints will require authentication
- Role-based access to case data
- Family contacts require explicit authorisation
- No sensitive case data in SMS/phone notifications
- Audit trail for all agent executions
- Documents encrypted at rest in production
