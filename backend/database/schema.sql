-- ==============================================================================
-- ORVAN AI Customer Support Employee Platform
-- Relational DDL Schema for libSQL (Turso) & SQLite
-- Multi-Tenant Isolation with Cascading Deletions and Performance Indices
-- ==============================================================================

PRAGMA foreign_keys = ON;

-- ------------------------------------------------------------------------------
-- 1. Tenant & Authentication Core
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tenants (
    id TEXT PRIMARY KEY,
    business_name TEXT NOT NULL,
    plan_tier TEXT DEFAULT 'starter', -- starter, growth, business
    status TEXT DEFAULT 'active',     -- active, suspended, pending
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    full_name TEXT DEFAULT '',
    password_hash TEXT NOT NULL,
    role TEXT DEFAULT 'admin',        -- owner, admin, support_agent
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE CASCADE
);

-- ------------------------------------------------------------------------------
-- 2. AI Employee Configuration Profile
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS ai_employees (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    name TEXT NOT NULL,
    role_title TEXT DEFAULT 'Support Specialist',
    avatar_url TEXT,
    greeting_message TEXT,
    personality_style TEXT DEFAULT 'professional', -- friendly, professional, premium, technical
    tone_balance REAL DEFAULT 0.5,                 -- 0.0 (casual) to 1.0 (formal)
    response_depth TEXT DEFAULT 'concise',         -- concise, detailed
    empathy_level REAL DEFAULT 0.8,
    emoji_policy TEXT DEFAULT 'occasional',         -- never, occasional, frequent
    brand_voice_prompt TEXT,
    widget_color_hex TEXT DEFAULT '#4F46E5',
    is_active BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE CASCADE
);

-- ------------------------------------------------------------------------------
-- 3. Ingestion & Document Registry
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    ai_employee_id TEXT NOT NULL,
    source_type TEXT NOT NULL,                     -- website_crawler, pdf, csv, manual_faq
    source_url TEXT,
    file_key TEXT,                                 -- Cloudflare R2 object key
    title TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    status TEXT DEFAULT 'indexed',                 -- pending, parsing, indexed, failed
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE CASCADE,
    FOREIGN KEY (ai_employee_id) REFERENCES ai_employees(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS document_chunks (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    document_id TEXT NOT NULL,
    vector_id TEXT NOT NULL,                       -- Reference to Qdrant/LanceDB UUID
    chunk_index INTEGER NOT NULL,
    token_count INTEGER NOT NULL,
    text_content TEXT NOT NULL,
    access_scope TEXT DEFAULT 'public',            -- public, internal, restricted
    FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE CASCADE,
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
);

-- ------------------------------------------------------------------------------
-- 4. Rules, Permissions & Tool Integrations
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS integrations (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    provider TEXT NOT NULL,                        -- generic_rest, shopify, woocommerce, webhook
    base_url TEXT NOT NULL,
    encrypted_auth_token TEXT,
    status TEXT DEFAULT 'connected',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS permissions (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    tool_name TEXT NOT NULL,                       -- check_order_status, query_inventory, create_ticket
    access_type TEXT NOT NULL,                     -- read, search, write, transactional
    is_enabled BOOLEAN DEFAULT FALSE,
    requires_human_approval BOOLEAN DEFAULT FALSE,
    rate_limit_per_session INTEGER DEFAULT 5,
    FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS business_rules (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    rule_type TEXT NOT NULL,                       -- scope_limit, forbidden_claim, escalation_trigger
    condition_pattern TEXT NOT NULL,
    enforcement_action TEXT NOT NULL,              -- decline_answer, handoff_human, sanitize_output
    is_active BOOLEAN DEFAULT TRUE,
    FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE CASCADE
);

-- ------------------------------------------------------------------------------
-- 5. Conversations, Execution & Human Escalation
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    ai_employee_id TEXT NOT NULL,
    customer_identifier TEXT,
    session_status TEXT DEFAULT 'ai_active',       -- ai_active, pending_human, human_active, resolved
    resolution_type TEXT,                          -- ai_resolved, human_resolved, abandoned
    summary TEXT,
    escalation_reason TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE CASCADE,
    FOREIGN KEY (ai_employee_id) REFERENCES ai_employees(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL,
    tenant_id TEXT NOT NULL,
    sender_type TEXT NOT NULL,                     -- customer, ai, human_agent, system
    message_text TEXT NOT NULL,
    evidence_citations TEXT,                       -- JSON array of referenced chunk IDs
    confidence_score REAL,
    sent_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE,
    FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS actions (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL,
    tenant_id TEXT NOT NULL,
    tool_name TEXT NOT NULL,
    parameter_payload TEXT NOT NULL,               -- JSON string
    execution_status TEXT NOT NULL,                -- initiated, success, failed, rejected
    response_payload TEXT,
    verification_passed BOOLEAN DEFAULT FALSE,
    executed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE,
    FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE CASCADE
);

-- ------------------------------------------------------------------------------
-- 6. Improvement Loop & Audit Trail
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS knowledge_feedback (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    conversation_id TEXT NOT NULL,
    unanswered_question TEXT NOT NULL,
    assigned_status TEXT DEFAULT 'backlog',        -- backlog, reviewed, published
    human_approved_answer TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    action_type TEXT NOT NULL,
    resource_type TEXT NOT NULL,
    metadata_json TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (tenant_id) REFERENCES tenants(id) ON DELETE CASCADE
);

-- ------------------------------------------------------------------------------
-- 7. High Performance Tenant Isolation Indices
-- ------------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_users_tenant ON users(tenant_id);
CREATE INDEX IF NOT EXISTS idx_ai_employees_tenant ON ai_employees(tenant_id);
CREATE INDEX IF NOT EXISTS idx_documents_tenant ON documents(tenant_id);
CREATE INDEX IF NOT EXISTS idx_documents_emp ON documents(ai_employee_id);
CREATE INDEX IF NOT EXISTS idx_document_chunks_tenant ON document_chunks(tenant_id);
CREATE INDEX IF NOT EXISTS idx_document_chunks_doc ON document_chunks(document_id);
CREATE INDEX IF NOT EXISTS idx_integrations_tenant ON integrations(tenant_id);
CREATE INDEX IF NOT EXISTS idx_permissions_tenant ON permissions(tenant_id);
CREATE INDEX IF NOT EXISTS idx_business_rules_tenant ON business_rules(tenant_id);
CREATE INDEX IF NOT EXISTS idx_conversations_tenant ON conversations(tenant_id);
CREATE INDEX IF NOT EXISTS idx_conversations_status ON conversations(session_status);
CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id);
CREATE INDEX IF NOT EXISTS idx_messages_tenant ON messages(tenant_id);
CREATE INDEX IF NOT EXISTS idx_actions_conversation ON actions(conversation_id);
CREATE INDEX IF NOT EXISTS idx_actions_tenant ON actions(tenant_id);
CREATE INDEX IF NOT EXISTS idx_knowledge_feedback_tenant ON knowledge_feedback(tenant_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_tenant ON audit_logs(tenant_id);
