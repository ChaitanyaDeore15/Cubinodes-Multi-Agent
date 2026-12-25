# CHANGELOG — AIBOS Platform

All notable changes to the Universal Multi-Agent AI Business Operating System (AIBOS) project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [1.0.0] - 2026-12-25

### Added
- **Phase 2: Department Hierarchy & Configurable Agent Registry**:
  - Full Department CRUD API (`/api/v1/departments`) with supervisor agent binding and per-tenant unique codes.
  - Configurable Agent Definitions, immutable Agent Versions (with rollback), and deployed Agent Instances (`/api/v1/agents`).
  - Automatic seeding of the Master Business Orchestrator, all 9 Department Supervisors, and 3 Specialist Agents per tenant.
  - Provider-independent LLM abstraction (`app/ai/llm_provider.py`) supporting **Groq (OpenAI-compatible)**, OpenAI, Anthropic, and Ollama with honest configuration reporting and per-call token/cost logging.
- **Phase 3: Central Tool Gateway, Governance & Audit Chain**:
  - Central policy-enforced Tool Gateway (`app/ai/gateway/gateway.py`) with 14 governed tools across Tier 1 (Read-Only), Tier 2 (Internal Reversible), and Tier 3 (Consequential External).
  - Prompt injection defense (`app/core/prompt_guard.py`) with XML boundary framing and dangerous pattern blocking.
  - Idempotency deduplication, input schema validation, agent ACL enforcement, and RBAC permission checks (`app/core/security.py`).
  - Human-in-the-Loop Approval Ticket system (`/api/v1/approvals`) with SHA-256 payload hashing, expiration enforcement, role verification, and workflow resumption.
  - External Integration Adapters catalog (`/api/v1/tools/integrations`) with Fernet-encrypted credentials (never exposed in API responses) and honest `NOT_CONFIGURED` status reporting.
  - Tamper-evident SHA-256 hash-chained immutable Audit Trail (`/api/v1/audit`, `/api/v1/audit/verify`).
- **Phase 4: Master Orchestrator, Department Supervisors & WebSockets**:
  - Real **LangGraph `StateGraph`** Master Business Orchestrator (`app/ai/orchestrator.py`) coordinating memory retrieval, department decomposition, supervisor execution, Tier 3 HITL checkpoint interruption, artifact synthesis, and post-approval resumption.
  - Inter-agent communication (`AgentMessage`), execution trace (`TaskStep`), deliverables (`TaskArtifact`), and workflow checkpoint persistence (`WorkflowExecution`).
  - JWT-authenticated room-based WebSocket streaming (`/ws/tasks/{task_id}`, `/ws/tenant`).
- **Phase 5: Shared Business Memory & Document Intelligence (RAG)**:
  - S3-compatible document storage backend (`app/core/storage.py`) using `boto3` with safe tenant-isolated local filesystem fallback.
  - Text extraction (PDF via `pypdf`, Markdown, TXT, CSV, JSON), sliding-window chunking, prompt injection scanning, and portable hybrid dense vector + BM25 keyword retrieval (`/api/v1/memory`).
- **Phase 6: Analytics, Agent Evaluations & SaaS Management**:
  - Real-time analytics overview (`/api/v1/analytics/overview`), LLM usage ledger, and automated safety/routing/HITL evaluation suite (`/api/v1/analytics/evaluations/run`).
  - SaaS subscription tiers (`STARTER`, `PRO`, `ENTERPRISE`), monthly usage accounting, quota enforcement, and sliding-window rate limiting.
- **Database Migrations**:
  - Alembic revision `002_full_platform` adding all Phases 2–6 tables, audit hash-chain columns, and PostgreSQL Row-Level Security (`ENABLE ROW LEVEL SECURITY` + tenant isolation policies) on all 21 tenant-scoped tables.
- **Frontend Control Plane UI**:
  - Full React + TypeScript + Tailwind + TanStack Query + Zustand + **Recharts** control plane with 10 live pages: Executive Dashboard, Departments, Agent Workforce (with version history & rollback), Task Orchestrator (with live WebSocket feed), Human Governance Approval Queue, Tool Gateway & Integrations, Shared Memory & RAG, Analytics & Evals, Audit Trail (with hash-chain verification), and System Settings (LLM providers, SaaS tiers/quotas, team RBAC).

### Fixed
- Refresh token endpoint now preserves and reloads authoritative user roles from the database.
- PostgreSQL RLS session variable is now applied *after* JWT verification inside `get_current_user_and_tenant`.
- Added `.env` support for local Groq testing without committing secrets.

---

## [0.1.0] - 2026-11-03

### Added
- System architecture baseline (10 documents in `docs/architecture/`).
- Phase 1 monorepo initialization, FastAPI core, React SPA scaffold, JWT auth foundation, baseline tenant isolation tests, Alembic `001_initial`, and Docker Compose.
