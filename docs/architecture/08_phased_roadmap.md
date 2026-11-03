# AIBOS — Phased Engineering Roadmap
**Version:** 1.0.0  
**Status:** In Progress (Phase 1 Baseline)

---

## Roadmap Overview

```mermaid
gantt
    title AIBOS Implementation Roadmap
    dateFormat  YYYY-MM-DD
    section Phase 1: Core Foundation
    Monorepo & Environment Setup       :done, p1_1, 2026-11-01, 1d
    FastAPI & PostgreSQL + Redis Setup :done, p1_2, 2026-11-02, 1d
    Auth, Tenant Isolation & Dashboard :active, p1_3, 2026-11-03, 1d
    
    section Phase 2: Department Management & Agents
    Department CRUD & Models           :p2_1, 2026-11-04, 2d
    Agent Registry & Dynamic Config    :p2_2, 2026-11-06, 2d
    LLM Provider Abstraction Layer     :p2_3, 2026-11-08, 2d
    
    section Phase 3: Tool Gateway & Governance
    Tool Gateway & Tier Classification :p3_1, 2026-11-10, 2d
    HITL Approval Queues & Resumption  :p3_2, 2026-11-12, 2d
    Audit Trail Engine & RLS Lockdown  :p3_3, 2026-11-14, 2d
    
    section Phase 4: Multi-Agent Orchestration
    LangGraph Master Orchestrator      :p4_1, 2026-11-16, 3d
    9 Department Supervisors           :p4_2, 2026-11-19, 3d
    Real-time Streaming WebSockets     :p4_3, 2026-11-22, 2d
    
    section Phase 5: Business Memory & RAG
    pgvector Hybrid Retrieval          :p5_1, 2026-11-24, 3d
    Document Chunking & S3 Storage     :p5_2, 2026-11-27, 2d
    
    section Phase 6: Production Polish & Analytics
    Agent Performance Metrics          :p6_1, 2026-11-29, 2d
    SaaS Billing & Quota Enforcement   :p6_2, 2026-12-01, 2d
```

---

## Detailed Phase Breakdown

### Phase 1: Core Architecture & Multi-Tenant Foundation (CURRENT MILESTONE)
- Monorepo directory setup (frontend, backend, docker, docs).
- FastAPI backend initialization with Pydantic v2 settings.
- PostgreSQL async engine & Redis connection with resilience fallbacks.
- Multi-tenant data model with Tenant & User tables.
- JWT authentication (Register, Login, Me, Token Refresh).
- PostgreSQL Row-Level Security baseline.
- React 19 + TypeScript + Vite frontend with Tailwind CSS and Zustand stores.
- Clean Modern Business Dashboard layout with live connection indicators.
- Docker Compose configuration for one-click environment startup.
- Comprehensive test suite for health, auth, and tenant isolation.

### Phase 2: Department Hierarchy & Configurable Agent Registry
- 9 Default Business Department database seeders.
- Agent Definition & Instance schema with JSONB prompt and tool specifications.
- Provider-independent LLM abstraction (OpenAI, Anthropic, Ollama).
- Frontend Department & Agent management consoles.

### Phase 3: Tool Gateway & Human-in-the-Loop Governance
- Central Tool Gateway with parameter schema validation.
- 3-Tier action governance (Read-Only, Reversible, Consequential).
- Approval ticket lifecycle and expiration engine.
- Cryptographic audit trail logger.
- Frontend Approval Center with interactive approval/rejection modal.

### Phase 4: Master Orchestrator & Department Supervisors
- Hierarchical LangGraph StateGraph engine.
- Master Business Orchestrator node.
- 9 Department Supervisor nodes with specialized domain routing.
- Checkpoint persistence and graph resumption upon approval.
- WebSocket streaming of agent thoughts and tool outputs.

### Phase 5: Shared Business Memory & Document Intelligence (RAG)
- PostgreSQL `pgvector` dense vector indexing.
- Hybrid BM25 keyword + dense vector retriever.
- Document ingestion pipeline (PDF, DOCX, Markdown).
- Ephemeral agent scratchpad memory integration.

### Phase 6: Monitoring, Analytics & SaaS Management
- Token usage tracking and cost calculator per department.
- Agent evaluation benchmarks and latency monitoring.
- SaaS subscription tier limits and rate limiting.
- End-to-end integration test harness.
