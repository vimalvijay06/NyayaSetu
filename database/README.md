# NyayaSetu — Database

## Overview

This directory contains the PostgreSQL database schema and setup instructions for NyayaSetu.

**Database name:** `nyayasetu`  
**Recommended version:** PostgreSQL 16+

## Setup

```bash
# Create database
psql -U postgres -c "CREATE DATABASE nyayasetu;"

# Apply schema
psql -U postgres -d nyayasetu -f schema.sql
```

## Tables

| Table | Description |
|---|---|
| `users` | Authenticated users (citizens, legal-aid workers, admins) |
| `cases` | Citizen and undertrial cases |
| `documents` | Uploaded document metadata |
| `case_facts` | Extracted and verified facts per case |
| `case_timeline` | Chronological events for a case |
| `legal_analysis` | Agent reasoning results |
| `legal_sources` | Retrieved legal provisions and judgments |
| `precedents` | Case precedents |
| `risk_flags` | Risk flags identified by Agent 3 |
| `drafts` | AI-generated draft documents |
| `legal_aid_routes` | Legal-aid routing results |
| `tracking_events` | Status and escalation events |
| `family_contacts` | Authorised family/contacts for undertrial cases |
| `notifications` | Notification records |
| `agent_logs` | Audit trail of all agent executions |

## Notes

- All IDs use UUID format
- All timestamps are UTC
- Sensitive data will be encrypted at rest in production
- This schema is a foundation — extend as needed during development
