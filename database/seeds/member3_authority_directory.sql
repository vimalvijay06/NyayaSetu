-- ============================================================
-- Member 3 — Authority Directory + SLA config (PostgreSQL)
-- Run after database/schema.sql
-- ============================================================

CREATE TABLE IF NOT EXISTS authority_directory (
    id              SERIAL PRIMARY KEY,
    case_type       VARCHAR(64) NOT NULL,
    authority_type  VARCHAR(64) NOT NULL,
    name            VARCHAR(255) NOT NULL,
    district        VARCHAR(100) NOT NULL,
    state           VARCHAR(100) NOT NULL,
    address         TEXT,
    phone           VARCHAR(50),
    email           VARCHAR(255),
    jurisdiction    VARCHAR(255),
    latitude        DOUBLE PRECISION,
    longitude       DOUBLE PRECISION,
    is_active       BOOLEAN DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS member3_case_timeline (
    id              SERIAL PRIMARY KEY,
    case_id         VARCHAR(64) NOT NULL,
    state           VARCHAR(100) NOT NULL,
    timestamp       TIMESTAMP WITHOUT TIME ZONE DEFAULT NOW(),
    actor           VARCHAR(100) DEFAULT 'system',
    notes           TEXT
);

CREATE TABLE IF NOT EXISTS member3_case_tracking_meta (
    id              SERIAL PRIMARY KEY,
    case_id         VARCHAR(64) NOT NULL UNIQUE,
    current_state   VARCHAR(100),
    next_deadline   TIMESTAMP WITHOUT TIME ZONE,
    sla_status      VARCHAR(32) DEFAULT 'on_track',
    escalation_count INTEGER DEFAULT 0,
    case_type       VARCHAR(64),
    updated_at      TIMESTAMP WITHOUT TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS member3_sla_config (
    id              SERIAL PRIMARY KEY,
    case_type       VARCHAR(64) NOT NULL UNIQUE,
    response_days   INTEGER NOT NULL DEFAULT 30,
    reminder_days_before INTEGER NOT NULL DEFAULT 3,
    description     TEXT
);

CREATE TABLE IF NOT EXISTS member3_notification_log (
    id              SERIAL PRIMARY KEY,
    case_id         VARCHAR(64) NOT NULL,
    channel         VARCHAR(32) NOT NULL,
    language        VARCHAR(8) DEFAULT 'en',
    message         TEXT,
    explanation_of  VARCHAR(64),
    delivery_status VARCHAR(32) DEFAULT 'queued',
    sent_at         TIMESTAMP WITHOUT TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_authority_case_type ON authority_directory(case_type);
CREATE INDEX IF NOT EXISTS idx_authority_district ON authority_directory(district);
CREATE INDEX IF NOT EXISTS idx_m3_timeline_case ON member3_case_timeline(case_id);
CREATE INDEX IF NOT EXISTS idx_m3_notif_case ON member3_notification_log(case_id);

-- Seed SLA configs
INSERT INTO member3_sla_config (case_type, response_days, reminder_days_before, description)
VALUES
    ('consumer_complaint', 30, 5, 'Consumer forum first response window'),
    ('salary_issue', 30, 5, 'Labour department grievance window'),
    ('pf_issue', 30, 5, 'EPFO grievance response window'),
    ('rti', 30, 5, 'RTI appeal / commission window'),
    ('domestic_abuse', 7, 2, 'Urgent protection-officer follow-up'),
    ('undertrial_bail', 15, 3, 'Bail-review / DLSA routing SLA'),
    ('property_dispute', 45, 7, 'Revenue / property dispute follow-up'),
    ('rental_dispute', 30, 5, 'Rental dispute follow-up'),
    ('elderly_support', 15, 3, 'Senior citizen maintenance tribunal window'),
    ('other', 30, 5, 'Default SLA')
ON CONFLICT (case_type) DO NOTHING;

-- Seed Tamil Nadu authorities (Kallakurichi + Chennai fallbacks)
INSERT INTO authority_directory
    (case_type, authority_type, name, district, state, address, phone, email, jurisdiction, latitude, longitude)
VALUES
('consumer_complaint', 'consumer_commission',
 'District Consumer Disputes Redressal Commission, Kallakurichi',
 'Kallakurichi', 'Tamil Nadu', 'Collectorate Campus, Kallakurichi, Tamil Nadu',
 '04151-222100', 'dcdrc.kallakurichi@tn.gov.in', 'Kallakurichi District', 11.7380, 78.9621),
('salary_issue', 'labour_department',
 'Office of the Labour Officer, Kallakurichi',
 'Kallakurichi', 'Tamil Nadu', 'Labour Department, Kallakurichi',
 '04151-222200', 'labour.kallakurichi@tn.gov.in', 'Kallakurichi District', 11.7400, 78.9650),
('pf_issue', 'epfo',
 'EPFO Regional Office (Villupuram / Kallakurichi jurisdiction)',
 'Kallakurichi', 'Tamil Nadu', 'EPFO, Villupuram Region',
 '1800118005', 'ro.viluppuram@epfindia.gov.in', 'Kallakurichi / Villupuram', 11.9400, 79.4900),
('rti', 'information_commission',
 'Tamil Nadu State Information Commission',
 'Chennai', 'Tamil Nadu', 'No.2, Thiyagaraya Road, Teynampet, Chennai – 600018',
 '044-24357580', 'scic@tn.gov.in', 'Tamil Nadu', 13.0400, 80.2500),
('domestic_abuse', 'protection_officer',
 'Protection Officer / District Social Welfare Office, Kallakurichi',
 'Kallakurichi', 'Tamil Nadu', 'District Social Welfare Office, Kallakurichi',
 '181', 'dsw.kallakurichi@tn.gov.in', 'Kallakurichi District', 11.7385, 78.9610),
('undertrial_bail', 'dlsa',
 'District Legal Services Authority, Kallakurichi',
 'Kallakurichi', 'Tamil Nadu', 'District Court Complex, Kallakurichi',
 '15100', 'dlsa.kallakurichi@tnlsa.gov.in', 'Kallakurichi District', 11.7390, 78.9630),
('property_dispute', 'revenue_court',
 'Revenue Divisional Office / Sub-Registrar, Kallakurichi',
 'Kallakurichi', 'Tamil Nadu', 'RDO Office, Kallakurichi',
 '04151-222300', 'rdo.kallakurichi@tn.gov.in', 'Kallakurichi District', 11.7370, 78.9600),
('rental_dispute', 'rent_controller',
 'Rent Controller / Civil Court, Kallakurichi',
 'Kallakurichi', 'Tamil Nadu', 'District Court Complex, Kallakurichi',
 '04151-222400', 'court.kallakurichi@tn.gov.in', 'Kallakurichi District', 11.7395, 78.9640),
('elderly_support', 'protection_officer',
 'Maintenance Tribunal / District Social Welfare, Kallakurichi',
 'Kallakurichi', 'Tamil Nadu', 'District Social Welfare Office, Kallakurichi',
 '14567', 'dsw.kallakurichi@tn.gov.in', 'Kallakurichi District', 11.7382, 78.9615),
('undertrial_bail', 'dlsa',
 'District Legal Services Authority, Chennai',
 'Chennai', 'Tamil Nadu', 'High Court Campus / District Court, Chennai',
 '15100', 'dlsa.chennai@tnlsa.gov.in', 'Chennai District', 13.0878, 80.2785),
('consumer_complaint', 'consumer_commission',
 'District Consumer Disputes Redressal Commission, Chennai (South)',
 'Chennai', 'Tamil Nadu', 'Chennai South, Tamil Nadu',
 '044-24321234', 'dcdrc.chennai@tn.gov.in', 'Chennai District', 13.0600, 80.2500),
('salary_issue', 'labour_department',
 'Commissionerate of Labour, Chennai',
 'Chennai', 'Tamil Nadu', 'DMS Campus, Teynampet, Chennai',
 '044-24321200', 'col.tn@nic.in', 'Tamil Nadu', 13.0450, 80.2480),
('other', 'dlsa',
 'Tamil Nadu State Legal Services Authority (TNSLSA)',
 'Chennai', 'Tamil Nadu', 'High Court Buildings, Chennai',
 '15100', 'tnslsa@tn.gov.in', 'Tamil Nadu', 13.0878, 80.2785);
