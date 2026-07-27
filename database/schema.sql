-- ============================================================
-- NyayaSetu Database Schema
-- Database: nyayasetu
-- PostgreSQL 16+
-- ============================================================
-- This is the INITIAL FOUNDATION schema.
-- Extend and migrate as development progresses.
-- All IDs use UUID. All timestamps are UTC.
-- ============================================================

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================================
-- USERS
-- ============================================================
CREATE TABLE IF NOT EXISTS users (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    username        VARCHAR(100) UNIQUE NOT NULL,
    email           VARCHAR(255) UNIQUE,
    phone           VARCHAR(20),
    role            VARCHAR(50) NOT NULL DEFAULT 'CITIZEN',
    -- Roles: CITIZEN, LEGAL_AID_WORKER, FAMILY, LAWYER, ADMIN
    district        VARCHAR(100),
    state           VARCHAR(100),
    preferred_language VARCHAR(20) DEFAULT 'en',
    is_active       BOOLEAN DEFAULT TRUE,
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================
-- CASES
-- ============================================================
CREATE TABLE IF NOT EXISTS cases (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID REFERENCES users(id),
    workflow_type   VARCHAR(20) NOT NULL,
    -- Values: CITIZEN, UNDERTRIAL
    case_category   VARCHAR(100),
    -- E.g. RENTAL_DISPUTE, CONSUMER_DISPUTE, UNDERTRIAL_SUPPORT
    status          VARCHAR(50) DEFAULT 'CASE_CREATED',
    priority        VARCHAR(20),
    -- HIGH, MEDIUM, LOW
    case_readiness  VARCHAR(20),
    -- COMPLETE, PARTIAL, INCOMPLETE
    human_review_required BOOLEAN DEFAULT FALSE,

    -- Citizen-specific
    problem_description TEXT,

    -- Undertrial-specific
    cnr             VARCHAR(50),
    fir_number      VARCHAR(100),
    court           VARCHAR(255),
    district        VARCHAR(100),
    case_type       VARCHAR(100),
    case_status_text TEXT,

    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================
-- DOCUMENTS
-- ============================================================
CREATE TABLE IF NOT EXISTS documents (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id         UUID REFERENCES cases(id),
    user_id         UUID REFERENCES users(id),
    file_name       VARCHAR(255) NOT NULL,
    file_path       TEXT NOT NULL,
    -- Relative path under storage/documents/
    document_type   VARCHAR(100),
    -- FIR, COURT_ORDER, RENTAL_AGREEMENT, INVOICE, etc.
    mime_type       VARCHAR(100),
    file_size_bytes BIGINT,
    ocr_text        TEXT,
    -- Extracted text (future Tesseract integration)
    uploaded_at     TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================
-- CASE FACTS
-- ============================================================
CREATE TABLE IF NOT EXISTS case_facts (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id         UUID REFERENCES cases(id),
    fact_type       VARCHAR(50),
    -- extracted | verified | discrepancy
    fact_key        VARCHAR(255),
    fact_value      TEXT,
    source_agent    VARCHAR(100),
    confidence      VARCHAR(20),
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================
-- CASE TIMELINE
-- ============================================================
CREATE TABLE IF NOT EXISTS case_timeline (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id         UUID REFERENCES cases(id),
    event_type      VARCHAR(100),
    event_title     VARCHAR(255),
    event_description TEXT,
    event_date      TIMESTAMP WITH TIME ZONE,
    is_deadline     BOOLEAN DEFAULT FALSE,
    is_completed    BOOLEAN DEFAULT FALSE,
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================
-- LEGAL ANALYSIS (Agent results summary)
-- ============================================================
CREATE TABLE IF NOT EXISTS legal_analysis (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id         UUID REFERENCES cases(id),
    agent_name      VARCHAR(100),
    status          VARCHAR(50),
    -- SUCCESS, PARTIAL, FAILED, HUMAN_REVIEW_REQUIRED
    analysis_data   JSONB,
    explanation     TEXT,
    human_review_required BOOLEAN DEFAULT FALSE,
    executed_at     TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================
-- LEGAL SOURCES
-- ============================================================
CREATE TABLE IF NOT EXISTS legal_sources (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id         UUID REFERENCES cases(id),
    source_name     VARCHAR(255),
    document_title  VARCHAR(500),
    court           VARCHAR(255),
    published_date  DATE,
    citation        VARCHAR(500),
    retrieved_text  TEXT,
    relevance_score DECIMAL(5, 4),
    retrieved_at    TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================
-- PRECEDENTS
-- ============================================================
CREATE TABLE IF NOT EXISTS precedents (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id         UUID REFERENCES cases(id),
    case_title      VARCHAR(500),
    court           VARCHAR(255),
    judgment_date   DATE,
    citation        VARCHAR(500),
    summary         TEXT,
    relevance_score DECIMAL(5, 4),
    retrieved_at    TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================
-- RISK FLAGS (Agent 3 output)
-- ============================================================
CREATE TABLE IF NOT EXISTS risk_flags (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id         UUID REFERENCES cases(id),
    document_id     UUID REFERENCES documents(id),
    flag_type       VARCHAR(100),
    clause_text     TEXT,
    flag_reason     TEXT,
    severity        VARCHAR(20),
    -- HIGH, MEDIUM, LOW, INFORMATIONAL
    human_review_required BOOLEAN DEFAULT FALSE,
    flagged_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================
-- DRAFTS (Agent 6 output)
-- ============================================================
CREATE TABLE IF NOT EXISTS drafts (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id         UUID REFERENCES cases(id),
    draft_type      VARCHAR(100),
    -- COMPLAINT_LETTER, RTI_DRAFT, LEGAL_NOTICE, CASE_BRIEF, etc.
    title           VARCHAR(500),
    content         TEXT,
    legal_sources_used JSONB,
    language        VARCHAR(20) DEFAULT 'en',
    disclaimer      TEXT DEFAULT 'AI-generated draft. Human/legal review required before formal use.',
    is_reviewed     BOOLEAN DEFAULT FALSE,
    reviewed_by     UUID REFERENCES users(id),
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================
-- LEGAL AID ROUTES (Agent 7 output)
-- ============================================================
CREATE TABLE IF NOT EXISTS legal_aid_routes (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id         UUID REFERENCES cases(id),
    route_type      VARCHAR(100),
    -- DLSA, TLSC, SLSA, GRIEVANCE_AUTHORITY, OTHER
    organisation_name VARCHAR(255),
    contact_details JSONB,
    district        VARCHAR(100),
    state           VARCHAR(100),
    notes           TEXT,
    recommended_at  TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================
-- TRACKING EVENTS (Agent 8 output)
-- ============================================================
CREATE TABLE IF NOT EXISTS tracking_events (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id         UUID REFERENCES cases(id),
    previous_status VARCHAR(100),
    new_status      VARCHAR(100),
    event_description TEXT,
    triggered_by    VARCHAR(100),
    -- AGENT | HUMAN | SYSTEM
    escalation_required BOOLEAN DEFAULT FALSE,
    follow_up_date  TIMESTAMP WITH TIME ZONE,
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================
-- FAMILY CONTACTS (Undertrial authorised contacts)
-- ============================================================
CREATE TABLE IF NOT EXISTS family_contacts (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id         UUID REFERENCES cases(id),
    contact_name    VARCHAR(255),
    relationship    VARCHAR(100),
    phone           VARCHAR(20),
    is_authorised   BOOLEAN DEFAULT FALSE,
    authorised_by   UUID REFERENCES users(id),
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================
-- NOTIFICATIONS (Agent 9 output)
-- ============================================================
CREATE TABLE IF NOT EXISTS notifications (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id         UUID REFERENCES cases(id),
    user_id         UUID REFERENCES users(id),
    channel         VARCHAR(50),
    -- WEB | SMS | VOICE | EMAIL
    message         TEXT,
    is_sent         BOOLEAN DEFAULT FALSE,
    sent_at         TIMESTAMP WITH TIME ZONE,
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================
-- AGENT LOGS (Audit trail)
-- ============================================================
CREATE TABLE IF NOT EXISTS agent_logs (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id         UUID REFERENCES cases(id),
    agent_name      VARCHAR(100) NOT NULL,
    status          VARCHAR(50),
    -- SUCCESS, PARTIAL, FAILED, HUMAN_REVIEW_REQUIRED
    input_snapshot  JSONB,
    output_snapshot JSONB,
    sources_used    JSONB,
    execution_time_ms INTEGER,
    human_review_required BOOLEAN DEFAULT FALSE,
    errors          TEXT,
    executed_at     TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================
-- INDEXES (Basic performance indexes)
-- ============================================================
CREATE INDEX IF NOT EXISTS idx_cases_user_id ON cases(user_id);
CREATE INDEX IF NOT EXISTS idx_cases_workflow_type ON cases(workflow_type);
CREATE INDEX IF NOT EXISTS idx_cases_cnr ON cases(cnr);
CREATE INDEX IF NOT EXISTS idx_documents_case_id ON documents(case_id);
CREATE INDEX IF NOT EXISTS idx_legal_analysis_case_id ON legal_analysis(case_id);
CREATE INDEX IF NOT EXISTS idx_tracking_events_case_id ON tracking_events(case_id);
CREATE INDEX IF NOT EXISTS idx_agent_logs_case_id ON agent_logs(case_id);
CREATE INDEX IF NOT EXISTS idx_notifications_user_id ON notifications(user_id);

-- ============================================================
-- END OF SCHEMA
-- ============================================================
