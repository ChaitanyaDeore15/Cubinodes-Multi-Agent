# AIBOS — Development Task Dependency Graph
**Version:** 1.0.0  
**Scope:** Milestone & Task Prerequisites

---

## 1. Development Task DAG

```mermaid
flowchart TD
    %% Phase 1 Foundation
    T1_1["1.1 Monorepo & Directory Setup"] --> T1_2["1.2 Backend Config & Database Engine"]
    T1_1 --> T1_3["1.3 Frontend Vite & Tailwind Scaffold"]
    T1_2 --> T1_4["1.4 Multi-Tenant DB Schema & Alembic"]
    T1_4 --> T1_5["1.5 JWT Auth & Tenant Context Middleware"]
    T1_5 --> T1_6["1.6 Health & Auth API Endpoints"]
    T1_3 --> T1_7["1.7 Frontend Zustand Store & TanStack Query"]
    T1_6 --> T1_8["1.8 Frontend Auth & Dashboard UI Integration"]
    T1_7 --> T1_8
    T1_5 --> T1_9["1.9 Pytest Suite & Tenant Isolation Verification"]
    T1_6 --> T1_10["1.10 Docker Compose & Local Environment"]
    T1_8 --> P1_DONE["★ Phase 1 Milestone Verification"]
    T1_9 --> P1_DONE
    T1_10 --> P1_DONE

    %% Phase 2 Departments & Agents
    P1_DONE --> T2_1["2.1 Department Management API & Models"]
    P1_DONE --> T2_2["2.2 Agent Registry & Dynamic Config Schema"]
    T2_1 --> T2_3["2.3 9 Department Seeders & UI Console"]
    T2_2 --> T2_4["2.4 LLM Provider Abstraction Layer"]

    %% Phase 3 Tool Gateway & HITL
    T2_4 --> T3_1["3.1 Central Tool Gateway & Tier Engine"]
    T3_1 --> T3_2["3.2 Human Approval Ticket Engine"]
    T3_2 --> T3_3["3.3 Frontend Approval Center & Decision Modals"]
    T3_1 --> T3_4["3.4 Cryptographic Audit Trail Logger"]

    %% Phase 4 Multi-Agent Orchestration
    T3_2 --> T4_1["4.1 LangGraph Master Business Orchestrator"]
    T2_3 --> T4_2["4.2 Department Supervisor Graph Nodes"]
    T4_1 --> T4_3["4.3 Hierarchical Task Execution Engine"]
    T4_2 --> T4_3
    T4_3 --> T4_4["4.4 Real-time WebSocket Thought Streaming"]

    %% Phase 5 Memory & RAG
    P1_DONE --> T5_1["5.1 PostgreSQL pgvector Extension & Table"]
    T5_1 --> T5_2["5.2 Document Ingestion & Chunking Pipeline"]
    T5_2 --> T5_3["5.3 Hybrid Dense/Sparse RAG Retriever"]
    T5_3 --> T4_3

    %% Phase 6 Production & Analytics
    T4_4 --> T6_1["6.1 Agent Performance & Latency Analytics"]
    T4_4 --> T6_2["6.2 SaaS Subscription & Quota Enforcement"]
    T6_1 --> P6_DONE["★ Production Multi-Agent OS Release"]
    T6_2 --> P6_DONE
```
