# NyayaSetu — Document Storage

## Overview

This directory holds file-based document storage for local development.

**Do NOT store real or confidential legal documents here.**
**Use only fictional/demo documents during development.**

---

## Directory Structure

```
storage/
├── documents/    ← Uploaded user documents (dev/demo only)
├── generated/    ← AI-generated draft documents
└── README.md
```

---

## documents/

Uploaded documents during development:
- Demo FIR copies
- Demo rental agreements
- Demo invoices
- Demo court orders

Naming convention: `{case_id}_{document_type}_{timestamp}.{ext}`

---

## generated/

AI-generated draft documents:
- Draft complaint letters
- Draft legal notices
- Draft RTI applications
- Case briefs

Naming convention: `{case_id}_{draft_type}_{timestamp}.pdf`

---

## Production

In production, this local storage will be replaced with:
- Secure cloud object storage (e.g., AWS S3 or equivalent)
- Encryption at rest
- Strict access control per case and user

---

## .gitignore

Runtime files in `documents/` and `generated/` are excluded from Git.
Only `.gitkeep` placeholder files are tracked to preserve directory structure.
