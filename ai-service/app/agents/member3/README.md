# NyayaSetu — Member 3: Action, Tracking & Communication

Owns **Agents 7–9** in the AI service.

| Agent | File | Responsibility |
|-------|------|----------------|
| 7 | `legal_aid_matching_agent.py` | Route case → authority / legal-aid (rule directory + nearest fallback) |
| 8 | `escalation_tracking_agent.py` | Timeline, SLA, reminders, escalations |
| 9 | `explainability_communication_agent.py` | Plain-language explanations + SMS/voice/dashboard |

## Quick start

```bash
cd ai-service
python -m venv venv
# Windows
venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
pytest app/agents/member3/tests -v
```

Optional PostgreSQL seed (after `database/schema.sql`):

```bash
psql -U postgres -d nyayasetu -f database/seeds/member3_authority_directory.sql
```

In-memory directory is used automatically when the DB is unreachable — fine for local MVP/tests.

## API (also in `/docs`)

Shared CaseState pipeline (compatible with Member 1/2):

- `POST /api/legal-aid`
- `POST /api/tracking`
- `POST /api/communication`

Member 3 §3 contracts:

- `POST /api/legal-aid-matching` — Agent 7 input/output
- `POST /api/tracking/update-state` / `GET /api/tracking/{case_id}` — Agent 8
- `POST /api/notify` — Agent 9
- `POST /api/case-action` — Agent 7 → 8 → 9 orchestrator
- `POST /api/tracking/sla-scan` — run reminder/escalation job once

## Safety rules

- Never claim a lawyer has been appointed unless an authorised system confirms it.
- SMS/voice run in **test mode** by default (`SMS_TEST_MODE=true`).
- AI explanations are informational — not formal legal advice.
