# NyayaSetu — Git Workflow

## Repository Structure

There is **ONE** common GitHub repository for all three team members.

```
origin/main
origin/develop
    ├── origin/member1
    ├── origin/member2
    └── origin/member3
```

---

## Branch Strategy

| Branch | Purpose |
|---|---|
| `main` | Stable, demo-ready code only |
| `develop` | Integration branch — all members merge here |
| `member1` | Member 1's development branch |
| `member2` | Member 2's development branch |
| `member3` | Member 3's development branch |

---

## Initial Setup (All Members)

```bash
# Clone the repository
git clone https://github.com/YOUR_ORG/nyayasetu.git
cd nyayasetu

# Set up your branch (replace X with your member number)
git checkout develop
git checkout -b memberX
git push -u origin memberX
```

---

## Daily Workflow

### Starting Work

```bash
# Sync with latest develop before starting
git checkout develop
git pull origin develop
git checkout member1          # or member2 / member3
git merge develop             # merge latest changes
```

### Committing Work

```bash
git add .
git commit -m "feat(intake-agent): add CNR extraction placeholder"
git push origin member1
```

### Integrating to Develop

When a feature is ready:
```bash
# Create a PR from memberX → develop on GitHub
# Minimum: 1 review from another member before merging
```

### Syncing with Main (Stable Releases)

```bash
# Only team lead merges develop → main
git checkout main
git merge develop
git push origin main
```

---

## Ownership Areas

### Member 1 Primarily Owns

```
ai-service/app/agents/member1/
  ├── intake_agent.py
  ├── legal_reasoning_verification_agent.py
  └── risk_eligibility_agent.py
```

### Member 2 Primarily Owns

```
ai-service/app/agents/member2/
  ├── legal_research_agent.py
  ├── priority_action_agent.py
  └── auto_draft_agent.py
```

### Member 3 Primarily Owns

```
ai-service/app/agents/member3/
  ├── legal_aid_matching_agent.py
  ├── escalation_tracking_agent.py
  └── explainability_communication_agent.py
```

### Shared Areas (Coordinate Before Changing)

```
ai-service/app/schemas/         ← CaseState, AgentResult (ALL members use these)
ai-service/app/services/        ← Shared services
ai-service/app/providers/       ← Provider abstractions
ai-service/app/orchestrator/    ← Workflow router
ai-service/app/api/             ← API routes
ai-service/app/main.py
ai-service/requirements.txt
frontend/
backend/
database/
```

---

## Commit Message Convention

Use conventional commits format:

```
type(scope): short description

Examples:
feat(intake-agent): add PDF extraction placeholder
fix(case-state): correct optional field types
docs(agents): update Agent 3 eligibility rules
chore(deps): add httpx to requirements.txt
refactor(orchestrator): reorganize workflow routing
test(member1): add unit test for CNR validation
```

---

## Conflict Resolution

1. **Schema changes** (`case_state.py`, `agent_result.py`): Discuss on the group chat before changing. Any member can propose, all three must agree.
2. **Shared services**: Coordinate via GitHub Issues before modifying.
3. **Agent files**: Each member has full ownership. No conflict expected on agent files.

---

## Pull Request Rules

1. All PRs go from `memberX → develop` (never directly to `main`)
2. At least one other member must review
3. CI must pass (when configured)
4. Resolve all merge conflicts before requesting review
5. Squash commits for cleanliness when merging

---

## Recommended Commit Cadence

- Commit at least once per working session
- Push to your branch daily
- Create a PR to `develop` at end of each completed feature
- Keep PRs small and focused

---

## Tagging Releases

For hackathon demos:
```bash
git tag -a v0.1.0-demo -m "Hackathon demo build"
git push origin v0.1.0-demo
```
