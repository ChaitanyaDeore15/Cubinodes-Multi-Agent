# AIBOS — System Architecture Document
**Version:** 1.0.0  
**Status:** Approved Architecture Baseline  
**System:** Universal Multi-Agent AI Business Operating System (AIBOS)

---

## 1. Executive Summary

AIBOS is a cloud-native, multi-tenant AI Business Operating System that orchestrates specialized AI agents across nine business departments under strict human governance. Rather than functioning as an unstructured conversational chatbot, AIBOS models an enterprise enterprise hierarchy: a **Master Business Orchestrator** decomposes corporate objectives into department initiatives; **Department Supervisors** synthesize department context and assign granular operational tasks; and **Specialized Autonomous Agents** execute tasks via a strictly controlled **Tool Gateway**.

Every external consequence (financial transactions, external communications, database mutations, infrastructure provisioning) enforces **Human-in-the-Loop (HITL)** approval with cryptographic audit logging and Postgres Row-Level Security (RLS).

---

## 2. High-Level System Architecture (C4 Model - Level 2 Container Diagram)

```mermaid
flowchart TB
    subgraph Clients["Presentation Layer (Client Tier)"]
        UI["Web SPA\n(React 19 + TypeScript + Vite + Tailwind + shadcn/ui)"]
        WS_Client["Real-time Streaming Client\n(WebSocket / SSE Client)"]
    end

    subgraph Gateway["API & Governance Layer"]
        ReverseProxy["Reverse Proxy / API Gateway\n(Caddy / Traefik / NGINX)"]
        AuthModule["Auth & RBAC Middleware\n(JWT, Scopes, Tenant Context)"]
        RateLimiter["Rate Limiter & Abuse Guard\n(Redis Leaky Bucket)"]
    end

    subgraph BackendApp["Application & Orchestration Tier (FastAPI Backend)"]
        API["FastAPI REST & WebSocket Server"]
        TenantContext["Tenant Context Provider\n(Python ContextVars + RLS Session)"]
        
        subgraph OrchestrationEngine["Multi-Agent Orchestration Subsystem"]
            MasterOrchestrator["Master Business Orchestrator\n(LangGraph StateGraph)"]
            DeptSupervisor["Department Supervisors\n(Strategy, Finance, Sales, etc.)"]
            SpecialistAgents["Specialized Domain Agents\n(Financial Analyst, Copywriter, DevOps, etc.)"]
            HITLManager["Human Approval Engine\n(State Checkpointer & Resumption)"]
        end

        subgraph CoreGateways["Execution & Knowledge Gateways"]
            ToolGateway["Central Tool Gateway\n(Idempotency, Policy Check, Sandboxing)"]
            IntegrationAdapters["External Integration Adapters\n(CRM, ERP, Slack, Email, Cloud APIs)"]
            RAGModule["Document Intelligence & Memory\n(pgvector + BM25 Hybrid Retriever)"]
        end
    end

    subgraph DataTier["Data & State Storage Tier"]
        PG[("PostgreSQL 16 + pgvector\n(Relational Business Data + Vectors + RLS)")]
        RedisCache[("Redis 7+\n(Distributed Cache, Pub/Sub, Queues, Locks)")]
        ObjectStore[("S3-Compatible Object Store\n(MinIO / AWS S3 - Documents & Artifacts)")]
    end

    UI -->|HTTPS / REST API| ReverseProxy
    WS_Client -->|WSS / WebSockets| ReverseProxy
    ReverseProxy --> AuthModule
    AuthModule --> RateLimiter
    RateLimiter --> API
    API --> TenantContext
    TenantContext --> MasterOrchestrator
    MasterOrchestrator --> DeptSupervisor
    DeptSupervisor --> SpecialistAgents
    SpecialistAgents --> ToolGateway
    ToolGateway --> HITLManager
    HITLManager -->|If Consequential| UI
    ToolGateway -->|If Approved / Safe| IntegrationAdapters
    SpecialistAgents --> RAGModule
    RAGModule --> PG
    RAGModule --> ObjectStore
    API --> PG
    API --> RedisCache
    MasterOrchestrator --> RedisCache
```

---

## 3. Subsystem Breakdown

### 3.1 Authentication & Multi-Tenant Isolation
- **Tenant Scope:** Every business tenant receives a globally unique UUID. Every table in PostgreSQL contains a `tenant_id` foreign key.
- **PostgreSQL Row-Level Security (RLS):** Database sessions set a local session variable `SET LOCAL app.current_tenant_id = '...'`. PostgreSQL row policies enforce `tenant_id = current_setting('app.current_tenant_id')::uuid`. Even raw SQL queries cannot leak cross-tenant rows.
- **Tenant ContextVars:** In FastAPI, request middleware extracts and verifies the tenant ID from the signed JWT or subdomain, binding it to a Python `contextvars.ContextVar`.
- **RBAC Matrix:** Roles include `SUPER_ADMIN`, `TENANT_ADMIN`, `DEPT_HEAD`, `AGENT_OPERATOR`, `AUDITOR`, and `VIEWER`.

### 3.2 Master Business Orchestrator
- **Role:** High-level strategic goal decomposition.
- **Engine:** Built with **LangGraph**. Uses state machine persistence in PostgreSQL/Redis.
- **Function:** When an executive user submits a top-level business initiative (e.g., *"Launch Q3 Enterprise Marketing Campaign for Product X with \$50,000 budget"*), the Master Orchestrator:
  1. Validates company policies and strategic goals via shared business memory.
  2. Dispatches sub-initiatives to relevant Department Supervisors (Strategy, Finance, Marketing, Sales).
  3. Aggregates progress, handles inter-department dependencies, and presents unified execution updates.

### 3.3 Department Supervisors & Dynamic Specialist Workforce
The system launches with 9 standard departments:
1. **Strategy:** Corporate planning, OKR tracking, competitor benchmarking.
2. **Finance:** Budget validation, unit economics, invoice audits, cash flow simulation.
3. **Marketing:** Content production, campaign planning, SEO optimization, social scheduling.
4. **Sales:** Lead qualification, outreach drafts, CRM updates, pipeline analytics.
5. **Human Resources:** Job description generation, policy enforcement, onboarding assistance.
6. **Operations:** Process automation, workflow orchestration, resource allocation.
7. **Customer Support:** Ticket triage, sentiment analysis, response drafting, SLA tracking.
8. **Technology:** Architecture review, code generation, CI/CD pipeline triggers, vulnerability scans.
9. **Data Intelligence:** Metric tracking, SQL report generation, cohort analysis, forecasting.

**Agent Flexibility:** Agents are stored as database configurations (`AgentDefinition` and `AgentInstance`) with model parameters, system prompts, memory scopes, and tool access control lists (ACLs), allowing runtime modification without code deployments.

### 3.4 Governance & Central Tool Gateway
- **Zero Direct Tool Execution:** Agents do NOT call external APIs directly. They issue a structured `ToolExecutionRequest` to the `ToolGateway`.
- **Classification:**
  - *Read-Only (Tier 1):* Database read, document retrieval, status checks $\rightarrow$ Automatically executed.
  - *Internal Reversible (Tier 2):* Creating a draft email, creating an internal task, scratchpad calculation $\rightarrow$ Automatically executed with audit log.
  - *Consequential / External (Tier 3):* Sending external emails, paying invoices, modifying live databases, deploying code $\rightarrow$ **Execution Paused**. A human approval ticket is generated with payload diff and timeout.
- **Idempotency:** Every tool execution has an `idempotency_key` (SHA-256 of tenant_id + tool_name + ordered params) to eliminate duplicate side effects.

### 3.5 Shared Business Memory & Document Intelligence (RAG)
- **Hybrid Search:** PostgreSQL with `pgvector` for dense semantic embeddings (cosine similarity) combined with PostgreSQL full-text search (`tsvector` with BM25 ranking) for high-recall hybrid retrieval.
- **Scoping:** Memory is stratified into:
  1. *Enterprise Memory:* Mission, company policies, brand guidelines, compliance rules.
  2. *Department Memory:* Department SOPs, past campaigns, quarterly numbers.
  3. *Agent Working Memory:* Ephemeral scratchpad for multi-turn task synthesis.
- **Document Ingestion:** Text extraction (PDF, DOCX, Markdown, CSV), chunking with token-aware sliding window, semantic metadata tagging, and vector generation.

---

## 4. Scalability & Availability Architecture

1. **Stateless API Tier:** Backend instances run horizontally behind a load balancer. Session state is externalized to Redis and PostgreSQL.
2. **Asynchronous Task Processing:** Long-running agent reasoning and batch tool executions run as background workers decoupled via Redis task queues.
3. **Real-time Event Streaming:** WebSockets stream agent thinking steps, tool invocations, and approval requests to the frontend with room-based tenant/department routing.
