-- =====================================================================
-- Helpdesk database schema
--   hr        : employee master data (contains PII columns on purpose)
--   helpdesk  : tickets raised by the agent (mock create_ticket tool)
--   kb        : RAG knowledge base (pgvector embeddings of policy docs)
-- =====================================================================

CREATE EXTENSION IF NOT EXISTS vector;

CREATE SCHEMA IF NOT EXISTS hr;
CREATE SCHEMA IF NOT EXISTS helpdesk;
CREATE SCHEMA IF NOT EXISTS kb;

-- ---------------------------------------------------------------------
-- HR
-- ---------------------------------------------------------------------
CREATE TABLE hr.employees (
    employee_id       TEXT PRIMARY KEY CHECK (employee_id ~ '^E[0-9]{3}$'),
    full_name         TEXT        NOT NULL,
    work_email        TEXT        NOT NULL UNIQUE,
    department        TEXT        NOT NULL,
    job_title         TEXT        NOT NULL,
    manager_id        TEXT        REFERENCES hr.employees (employee_id),
    location          TEXT        NOT NULL,
    employment_type   TEXT        NOT NULL DEFAULT 'Full-time',
    date_of_joining   DATE        NOT NULL,
    status            TEXT        NOT NULL DEFAULT 'Active',
    -- Sensitive / PII columns. The MCP server's database role cannot read
    -- these: it only sees the hr.v_employee_directory view below.
    personal_email    TEXT,
    personal_phone    TEXT,
    pan_number        TEXT,
    bank_account      TEXT,
    home_address      TEXT,
    date_of_birth     DATE,
    annual_salary_inr NUMERIC(12, 2)
);

CREATE TABLE hr.leave_types (
    code               TEXT PRIMARY KEY,
    name               TEXT    NOT NULL,
    annual_entitlement INTEGER NOT NULL,
    carry_forward_max  INTEGER NOT NULL DEFAULT 0,
    description        TEXT
);

CREATE TABLE hr.leave_balances (
    employee_id     TEXT    NOT NULL REFERENCES hr.employees (employee_id),
    leave_year      INTEGER NOT NULL,
    leave_type      TEXT    NOT NULL REFERENCES hr.leave_types (code),
    entitled        NUMERIC(5, 1) NOT NULL,
    carried_forward NUMERIC(5, 1) NOT NULL DEFAULT 0,
    used            NUMERIC(5, 1) NOT NULL DEFAULT 0,
    PRIMARY KEY (employee_id, leave_year, leave_type)
);

CREATE TABLE hr.leave_requests (
    request_id   SERIAL PRIMARY KEY,
    employee_id  TEXT    NOT NULL REFERENCES hr.employees (employee_id),
    leave_type   TEXT    NOT NULL REFERENCES hr.leave_types (code),
    start_date   DATE    NOT NULL,
    end_date     DATE    NOT NULL,
    days         NUMERIC(5, 1) NOT NULL,
    status       TEXT    NOT NULL CHECK (status IN ('Pending', 'Approved', 'Rejected', 'Cancelled')),
    reason       TEXT,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE hr.it_assets (
    asset_tag      TEXT PRIMARY KEY,
    employee_id    TEXT REFERENCES hr.employees (employee_id),
    asset_type     TEXT NOT NULL,
    model          TEXT NOT NULL,
    serial_number  TEXT NOT NULL,
    assigned_on    DATE,
    warranty_until DATE
);

-- Directory view WITHOUT any PII columns.
CREATE VIEW hr.v_employee_directory AS
SELECT e.employee_id,
       e.full_name,
       e.work_email,
       e.department,
       e.job_title,
       e.manager_id,
       m.full_name AS manager_name,
       e.location,
       e.employment_type,
       e.date_of_joining,
       e.status
FROM hr.employees e
LEFT JOIN hr.employees m ON m.employee_id = e.manager_id;

-- Leave balance view with the computed remaining balance.
CREATE VIEW hr.v_leave_balance AS
SELECT b.employee_id,
       b.leave_year,
       b.leave_type,
       t.name AS leave_type_name,
       b.entitled,
       b.carried_forward,
       b.used,
       (b.entitled + b.carried_forward - b.used) AS remaining
FROM hr.leave_balances b
JOIN hr.leave_types t ON t.code = b.leave_type;

-- ---------------------------------------------------------------------
-- Helpdesk tickets (mock ticketing system for the create_ticket tool)
-- ---------------------------------------------------------------------
CREATE TABLE helpdesk.tickets (
    ticket_id    SERIAL PRIMARY KEY,
    ticket_ref   TEXT GENERATED ALWAYS AS ('TCK-' || lpad(ticket_id::text, 5, '0')) STORED,
    employee_id  TEXT REFERENCES hr.employees (employee_id),
    category     TEXT NOT NULL CHECK (category IN ('IT', 'HR')),
    priority     TEXT NOT NULL CHECK (priority IN ('P1', 'P2', 'P3', 'P4')),
    summary      TEXT NOT NULL,
    description  TEXT,
    status       TEXT NOT NULL DEFAULT 'Open',
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------
-- Knowledge base for RAG (768-dim embeddings, e.g. nomic-embed-text)
-- ---------------------------------------------------------------------
CREATE TABLE kb.chunks (
    id          BIGSERIAL PRIMARY KEY,
    doc_id      TEXT NOT NULL,
    doc_title   TEXT NOT NULL,
    section     TEXT NOT NULL,
    category    TEXT NOT NULL,
    chunk_index INTEGER NOT NULL,
    content     TEXT NOT NULL,
    embedding   vector(768) NOT NULL,
    UNIQUE (doc_id, chunk_index)
);

CREATE INDEX chunks_embedding_hnsw ON kb.chunks USING hnsw (embedding vector_cosine_ops);
