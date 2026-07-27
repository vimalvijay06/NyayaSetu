# NyayaSetu — Legal Safety Principles

## Overview

NyayaSetu is a **legal information, workflow assistance, decision support, and legal-aid coordination** platform.

It is **NOT** a law firm, a court, or a legal authority.

Every design decision must be evaluated against these principles.

---

## Core Safety Principles

### 1. Human-in-the-Loop (HITL)

NyayaSetu is explicitly designed as a **human-in-the-loop system**.

The AI pipeline must stop and wait for human review when:
- Agent confidence is insufficient
- Conflicting facts are detected
- High-risk legal issues are identified
- Undertrial legal-review indicators are present
- Source verification fails

**Status flags that trigger HITL:**
```
MORE_INFORMATION_REQUIRED
HUMAN_REVIEW_REQUIRED
LEGAL_REVIEW_REQUIRED
```

### 2. No Automatic Legal Decisions

The system must never:
- Grant or deny bail
- Declare a case won or lost
- Automatically file legal documents without human review
- Declare a contract illegal
- Declare a person guilty or innocent

The system may:
- Flag that legal review is recommended
- Explain why a clause is potentially concerning
- Recommend a grievance route
- Identify that information is missing

### 3. No Fabricated Legal Sources

The system must never:
- Invent a law
- Invent a judgment
- Invent a court order
- Invent government API data
- Present AI-generated content as an official verified legal document

When verified sources are unavailable, the system must return:
```
INSUFFICIENT_VERIFIED_SOURCES
```
or clearly indicate that the information could not be verified.

### 4. No Unsupported Probabilities

The system must never:
- State "You have a 73% chance of winning"
- Fabricate predictive legal outcomes
- Imply a legal result without verified evidence

If a future validated predictive model is developed, it must be based on a defensible, disclosed dataset with explicit disclaimers.

### 5. No Government System Bypass

The system must never:
- Scrape government websites in violation of terms of service
- Bypass CAPTCHAs
- Invent eCourts or government APIs
- Claim to have real-time government case data unless actually authorised

All government data integrations must use:
- Officially authorised APIs
- A provider abstraction that clearly labels mock vs real data

During development: `CASE_DATA_PROVIDER=mock`

### 6. Human Review Notice on Drafts

Every AI-generated legal draft must include:

> *"AI-generated draft. Human/legal review required before formal use."*

This notice must be:
- Visible in the generated document
- Not removable without explicit human action

### 7. Privacy-Aware Communication

SMS and phone notifications must:
- Not expose sensitive case details unnecessarily
- Only reach authorised contacts
- Be designed to reveal minimum necessary information

### 8. Role-Based Access

Sensitive case information (especially undertrial data) must be accessible only to:
- The case's associated citizen/family (with authorisation)
- Authorised legal-aid workers
- System administrators

No anonymous access to case data.

---

## What NyayaSetu Will Do

| Capability | Status |
|---|---|
| Provide verified legal information | ✅ Core |
| Assist with complaint and grievance workflows | ✅ Core |
| Retrieve and cite legal sources | ✅ Core |
| Flag potentially risky contract clauses | ✅ Core |
| Recommend legal-aid routes | ✅ Core |
| Generate reviewable legal drafts | ✅ With human review notice |
| Escalate to human when uncertain | ✅ Mandatory |
| Track case timelines and deadlines | ✅ Core |
| Explain AI reasoning to users | ✅ Core |

---

## What NyayaSetu Will NOT Do

| Prohibited Action | Reason |
|---|---|
| Act as a judge | Legal authority belongs to courts |
| Replace a qualified lawyer | Unauthorised legal practice |
| Grant or deny bail | Judicial/court authority only |
| Claim case-winning probabilities | Fabricated and misleading |
| Invent laws or judgments | Dangerous misinformation |
| Invent government APIs | Fabricated data |
| Automatically file legal documents | Human review required |
| Present unverified AI output as fact | Misleading and harmful |
| Scrape government websites | Possible ToS violation |
| Bypass CAPTCHAs | Prohibited |
| Store sensitive data without security | Privacy violation |

---

## Output Status Reference

| Status | Meaning |
|---|---|
| `MORE_INFORMATION_REQUIRED` | Insufficient information to proceed |
| `HUMAN_REVIEW_REQUIRED` | AI cannot safely continue; human needed |
| `LEGAL_REVIEW_REQUIRED` | Legal professional review is recommended |
| `NO_CURRENT_AUTOMATED_FLAG` | No flags found; does not mean no issue exists |
| `INSUFFICIENT_VERIFIED_SOURCES` | Could not find verified legal sources |

---

## Disclaimer Template

Every page and document produced by NyayaSetu should carry an appropriate disclaimer. Suggested text:

> NyayaSetu provides legal information, workflow assistance, and legal-aid coordination.
> It does not provide legal advice and does not create an attorney-client relationship.
> AI-generated content should be reviewed by a qualified lawyer before formal use.
> Legal decisions belong to qualified lawyers, legal authorities, and courts.

---

## Compliance Checklist (For Each Agent)

Before each agent is considered complete, verify:

- [ ] No fabricated legal sources in output
- [ ] No bail grant/denial outputs
- [ ] No automatic document filing without human gate
- [ ] Source metadata preserved where retrieved
- [ ] `HUMAN_REVIEW_REQUIRED` returned when appropriate
- [ ] Mock data clearly labeled as mock
- [ ] Legal draft disclaimer included in all draft outputs
- [ ] Role-based access enforced at the API level
