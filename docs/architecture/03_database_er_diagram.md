# AIBOS — Database ER Diagram & Schema Specification
**Version:** 1.0.0  
**Target RDBMS:** PostgreSQL 16+ with `pgvector` extension  
**Isolation Architecture:** Row-Level Security (RLS) with explicit Tenant IDs

---

## 1. High-Level Entity-Relationship Diagram

```mermaid
erDiagram
    TENANTS ||--o{ USERS : "contains"
    TENANTS ||--o{ DEPARTMENTS : "organizes"
    TENANTS ||--o{ AGENT_DEFINITIONS : "registers"
    TENANTS ||--o{ AGENT_INSTANCES : "deploys"
    TENANTS ||--o{ TASKS : "executes"
    TENANTS ||--o{ WORKFLOWS : "defines"
    TENANTS ||--o{ APPROVAL_TICKETS : "governs"
    TENANTS ||--o{ MEMORY_DOCUMENTS : "stores"
    TENANTS ||--o{ AUDIT_LOGS : "records"

    DEPARTMENTS ||--o{ AGENT_INSTANCES : "manages"
    DEPARTMENTS ||--o{ TASKS : "owns"
    
    USERS ||--o{ TASKS : "submits"
    USERS ||--o{ APPROVAL_TICKETS : "decides"
    USERS ||--o{ AUDIT_LOGS : "triggers"

    AGENT_DEFINITIONS ||--o{ AGENT_INSTANCES : "instantiates"
    
    TASKS ||--o{ TASK_STEPS : "contains"
    TASKS ||--o{ APPROVAL_TICKETS : "requests"
    TASKS ||--o{ TOOL_EXECUTIONS : "invokes"
    
    MEMORY_DOCUMENTS ||--o{ MEMORY_CHUNKS : "chunks_into"
    MEMORY_CHUNKS ||--o{ VECTOR_EMBEDDINGS : "embeds"

    TENANTS {
        uuid id PK
        string name
        string slug
        string tier
        jsonb settings
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }

    USERS {
        uuid id PK
        uuid tenant_id FK
        string email
        string hashed_password
        string full_name
        string role
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }

    DEPARTMENTS {
        uuid id PK
        uuid tenant_id FK
        string name
        string code
        string description
        uuid manager_agent_id FK
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }

    AGENT_DEFINITIONS {
        uuid id PK
        uuid tenant_id FK
        string name
        string role_type
        string system_prompt
        jsonb model_config
        jsonb tools_allowed
        integer version
        boolean is_active
        timestamp created_at
    }

    AGENT_INSTANCES {
        uuid id PK
        uuid tenant_id FK
        uuid definition_id FK
        uuid department_id FK
        string instance_name
        string status
        jsonb state_memory
        timestamp last_active_at
        timestamp created_at
    }

    TASKS {
        uuid id PK
        uuid tenant_id FK
        uuid submitted_by_user_id FK
        uuid department_id FK
        uuid assigned_agent_id FK
        string title
        text description
        string status
        string priority
        jsonb input_parameters
        jsonb output_result
        timestamp created_at
        timestamp completed_at
    }

    TASK_STEPS {
        uuid id PK
        uuid task_id FK
        uuid tenant_id FK
        uuid agent_id FK
        integer step_number
        string step_type
        text thought_process
        jsonb tool_call
        jsonb tool_result
        string status
        timestamp created_at
    }

    APPROVAL_TICKETS {
        uuid id PK
        uuid tenant_id FK
        uuid task_id FK
        uuid step_id FK
        string action_name
        string tier
        jsonb action_payload
        string status
        uuid decided_by_user_id FK
        text decision_reason
        timestamp expires_at
        timestamp decided_at
        timestamp created_at
    }

    TOOL_EXECUTIONS {
        uuid id PK
        uuid tenant_id FK
        uuid task_id FK
        string tool_name
        string idempotency_key
        string execution_tier
        jsonb request_params
        jsonb response_payload
        string status
        integer execution_duration_ms
        timestamp created_at
    }

    MEMORY_DOCUMENTS {
        uuid id PK
        uuid tenant_id FK
        uuid department_id FK
        string title
        string source_type
        string s3_uri
        jsonb metadata
        timestamp created_at
    }

    MEMORY_CHUNKS {
        uuid id PK
        uuid document_id FK
        uuid tenant_id FK
        integer chunk_index
        text chunk_text
        jsonb chunk_metadata
        timestamp created_at
    }

    VECTOR_EMBEDDINGS {
        uuid id PK
        uuid chunk_id FK
        uuid tenant_id FK
        vector embedding_1536
        string model_name
        timestamp created_at
    }

    AUDIT_LOGS {
        uuid id PK
        uuid tenant_id FK
        uuid user_id FK
        string actor_type
        string action
        string target_entity
        uuid target_id
        jsonb diff_payload
        string ip_address
        timestamp created_at
    }
```

---

## 2. Row-Level Security (RLS) Implementation Pattern

All multi-tenant tables enforce PostgreSQL RLS to prevent tenant data leakage even if an application SQL query accidentally omits the `WHERE tenant_id = :id` clause.

### PostgreSQL DDL Example
```sql
-- Enable RLS on every tenant table
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE departments ENABLE ROW LEVEL SECURITY;
ALTER TABLE tasks ENABLE ROW LEVEL SECURITY;
ALTER TABLE approval_tickets ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;

-- Create policy enforcing tenant isolation
CREATE POLICY tenant_isolation_users ON users
    AS RESTRICTIVE
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid);

CREATE POLICY tenant_isolation_tasks ON tasks
    AS RESTRICTIVE
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid);
```

In SQLAlchemy async sessions, each connection sets the tenant session parameter:
```python
await db.execute(text("SET LOCAL app.current_tenant_id = :tenant_id"), {"tenant_id": str(tenant_id)})
```
