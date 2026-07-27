# NyayaSetu
### Multi-Agent AI Access-to-Justice Platform

---

> **NyayaSetu is designed for legal information, workflow assistance, legal-aid coordination and decision support.**
> **It does not replace qualified lawyers, legal authorities or courts.**

---

## Problem

Millions of Indian citizens face two critical access-to-justice gaps:

1. **Ordinary citizens** struggle to understand their rights, navigate grievance systems, review agreements, and draft complaint letters — without access to affordable legal help.
2. **Undertrial prisoners and their families** often cannot access timely legal aid, understand court orders, or track case status — leading to preventable prolonged detention.

---

## Solution

**NyayaSetu** is a human-in-the-loop, multi-agent AI platform that bridges the gap between citizens and the legal system through:

- Legal information retrieval and explanation
- Workflow assistance for complaints and grievances
- Document risk analysis (agreements, contracts, FIRs, court orders)
- Legal-aid matching and routing
- Case tracking and deadline management
- Source-grounded AI reasoning (never fabricated)
- Human escalation when AI confidence is insufficient

---

## Two Unified Workflows

### 1. Citizen Legal Assistance

Help ordinary citizens with everyday legal problems:

| Problem Category | Examples |
|---|---|
| Rental disputes | Deposit not returned, illegal eviction |
| Consumer disputes | Refund not processed, defective product |
| Employment grievances | Salary withheld, PF not credited |
| RTI assistance | Filing, follow-up, appeals |
| Agreement review | Rental, employment, service contracts |
| Elderly support | Legal rights for senior citizens |

The system helps users:
- Explain their problem (text, voice, image, document)
- Understand the type of legal issue
- Retrieve relevant verified legal information
- Identify risks in agreements/documents
- Prepare complaint/representation drafts
- Find appropriate legal-aid or grievance routes
- Track their workflow with reminders

### 2. Undertrial / Court Case Support

Help authorised users, legal-aid workers and families with undertrial cases:

- CNR / case information intake
- FIR and court-document understanding
- Case information verification
- Custody information tracking
- Legal/bail-review screening
- Legal research and precedent retrieval
- Case prioritisation
- Lawyer-ready case briefs
- Legal-aid routing
- Hearing / status updates

---

## 9-Agent Architecture

```
MEMBER 1 — Case Understanding, Verification & Screening
├── Agent 1: Universal Intake Agent
├── Agent 2: Legal Reasoning & Case Verification Agent
└── Agent 3: Risk & Legal Eligibility Agent

MEMBER 2 — Legal Intelligence & Preparation
├── Agent 4: Legal Research & Precedent Agent
├── Agent 5: Priority & Action Intelligence Agent
└── Agent 6: Smart Auto-Draft Agent

MEMBER 3 — Action, Tracking & Communication
├── Agent 7: Legal Aid & Authority Matching Agent
├── Agent 8: Escalation & Tracking Agent
└── Agent 9: Explainability & Communication Agent
```

All agents communicate through a shared `CaseState` + `AgentResult` schema.  
The **Workflow Orchestrator** (not an agent) routes execution across agents.

---

## Three-Member Team Split

| Member | Ownership | Agents |
|---|---|---|
| **Member 1** | `ai-service/app/agents/member1/` | Agent 1, 2, 3 |
| **Member 2** | `ai-service/app/agents/member2/` | Agent 4, 5, 6 |
| **Member 3** | `ai-service/app/agents/member3/` | Agent 7, 8, 9 |

Branch structure:
```
main → develop → member1
                → member2
                → member3
```

---

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React + Vite |
| Main Backend | Java 21, Spring Boot, Maven |
| AI Service | Python + FastAPI |
| Main Database | PostgreSQL |
| Vector Database | ChromaDB *(future)* |
| LLM | Gemini API *(future)* |
| OCR | Tesseract *(future)* |
| Voice | Speech-to-Text + TTS *(future)* |
| Phone / SMS | Telephony provider e.g. Exotel *(future)* |
| Multi-Agent Orchestration | LangGraph *(future)* |
| File Storage | Local *(dev)* → Secure object storage *(future)* |
| Version Control | Git + GitHub |

---

## Architecture Overview

```
User (Web / Voice / Phone / SMS)
        │
        ▼
   React Frontend (Vite)           ← Port 5173
        │
        ▼
  Spring Boot Backend (Java 21)    ← Port 8080
   ├── Auth / RBAC
   ├── Case management
   ├── Document metadata
   ├── PostgreSQL interaction
   └── AI service orchestration
        │
        ▼
  FastAPI AI Service (Python)      ← Port 8000
   ├── Workflow Router (Orchestrator)
   ├── Agent 1: Universal Intake
   ├── Agent 2: Legal Reasoning & Verification
   ├── Agent 3: Risk & Eligibility
   ├── Agent 4: Legal Research & Precedent
   ├── Agent 5: Priority & Action Intelligence
   ├── Agent 6: Smart Auto-Draft
   ├── Agent 7: Legal Aid Matching
   ├── Agent 8: Escalation & Tracking
   └── Agent 9: Explainability & Communication
        │
        ▼
   PostgreSQL (Port 5432) + ChromaDB (future)
```

---

## Setup Instructions

### Prerequisites

- Node.js 20+
- Python 3.11+
- Java 21
- Maven 3.9+
- PostgreSQL 16+
- Git

---

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_ORG/nyayasetu.git
cd nyayasetu
```

### 2. React Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend will be available at: **http://localhost:5173**

### 3. Python AI Service

```bash
cd ai-service
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt

cp .env.example .env
# Edit .env with your GEMINI_API_KEY and DATABASE_URL

uvicorn app.main:app --reload --port 8000
```

AI Service will be available at: **http://localhost:8000**

Health check: **http://localhost:8000/health**

### 4. Spring Boot Backend

```bash
cd backend
./mvnw spring-boot:run
```

Backend will be available at: **http://localhost:8080**

### 5. Database

```bash
# Create the PostgreSQL database
psql -U postgres -c "CREATE DATABASE nyayasetu;"
psql -U postgres -d nyayasetu -f database/schema.sql
```

---

## Development Ports

| Service | Port |
|---|---|
| React (Vite) | 5173 |
| Spring Boot Backend | 8080 |
| FastAPI AI Service | 8000 |
| PostgreSQL | 5432 |

---

## Legal Safety

NyayaSetu is built around the following legal safety principles:

| The platform WILL | The platform will NOT |
|---|---|
| Provide verified legal information | Act as a judge |
| Assist with workflow and paperwork | Replace a qualified lawyer |
| Retrieve verified legal sources | Grant or deny bail |
| Escalate to human review when needed | Fabricate legal sources |
| Generate drafts marked for human review | Claim case-winning probabilities |
| Route to legal-aid organisations | Invent government APIs |
| Flag risky clauses with explanation | Automatically file documents |

All AI-generated legal drafts include:
> *"AI-generated draft. Human/legal review required before formal use."*

When information is insufficient, the system returns `MORE_INFORMATION_REQUIRED` or `HUMAN_REVIEW_REQUIRED`.

---

## Future Roadmap

- [ ] Gemini API integration (legal reasoning)
- [ ] ChromaDB + RAG (source-grounded legal retrieval)
- [ ] LangGraph multi-agent orchestration
- [ ] OCR (Tesseract) for document extraction
- [ ] Speech-to-Text + Text-to-Speech
- [ ] Telephony / SMS (Exotel or equivalent)
- [ ] Multilingual support (Hindi + regional languages)
- [ ] Human Lawyer / Legal-Aid Dashboard
- [ ] Agent Audit Trail
- [ ] Deadline & Reminder Engine
- [ ] Case Readiness / Evidence Completeness scoring
- [ ] Secure object storage for documents
- [ ] Production deployment

---

## Disclaimer

NyayaSetu is an AI-assisted legal information and workflow platform.
It is not a law firm and does not provide legal advice.
Use of this platform does not create an attorney-client relationship.
Always consult a qualified lawyer for formal legal matters.
