# AIBOS — Universal Multi-Agent AI Business Operating System

AIBOS is a cloud-native, multi-tenant AI Business Operating System that orchestrates specialized AI agents across nine business departments under strict human governance.

Unlike conversational chatbots or loose collections of isolated agents, AIBOS is a unified business execution platform where a central Master Business Orchestrator decomposes corporate initiatives, Department Supervisors coordinate operational workflows, and dynamic Specialist Agents perform tasks through a centralized, policy-governed Tool Gateway.

---

## 🏛️ System Architecture Baseline

Full architectural specifications are cataloged in `docs/architecture/`:

1. [01_system_architecture.md](docs/architecture/01_system_architecture.md): C4 Container model, 20 subsystem breakdown.
2. [02_directory_structure.md](docs/architecture/02_directory_structure.md): Complete Monorepo directory map.
3. [03_database_er_diagram.md](docs/architecture/03_database_er_diagram.md): Relational ER diagram, pgvector schema, and PostgreSQL Row-Level Security (RLS) enforcement.
4. [04_api_contracts.md](docs/architecture/04_api_contracts.md): RESTful JSON API contracts and WebSocket event streaming.
5. [05_agent_specifications.md](docs/architecture/05_agent_specifications.md): Master Orchestrator, 9 Department Supervisors, Specialist Agents, and execution state.
6. [06_security_architecture.md](docs/architecture/06_security_architecture.md): Zero-Trust AI governance, 3-tier action model, RBAC matrix, prompt injection defenses, secret management.
7. [07_workflow_execution_design.md](docs/architecture/07_workflow_execution_design.md): LangGraph StateGraph engine, state checkpointing, HITL pause/resumption, Redis pub/sub.
8. [08_phased_roadmap.md](docs/architecture/08_phased_roadmap.md): 6-Phase Engineering Roadmap.
9. [09_testing_strategy.md](docs/architecture/09_testing_strategy.md): Test pyramid, tenant isolation verification, and agent evaluation.
10. [10_dependency_graph.md](docs/architecture/10_dependency_graph.md): Development task dependency graph.

---

## 🚀 Initial Milestone (Phase 1) Completion Status

Phase 1 foundation is **complete and verified**:

- ✅ **Monorepo initialized:** Clean separation of `backend/`, `frontend/`, `docker/`, and `docs/`.
- ✅ **React frontend:** Built with React, Vite, TypeScript, Tailwind CSS, Lucide icons, TanStack Query, and Zustand. Builds cleanly (`npm run build`).
- ✅ **FastAPI backend:** Async backend with Pydantic v2 settings, CORS, modular API v1 routing, and custom exception envelopes.
- ✅ **PostgreSQL connection & RLS:** Async SQLAlchemy engine, tenant context provider (`ContextVar`), and PostgreSQL Row-Level Security readiness.
- ✅ **Redis connection:** Async client with health latency probes and graceful local memory fallback.
- ✅ **Database migrations:** Alembic migration environment and baseline schema for `tenants`, `users`, `departments`, and `audit_logs`.
- ✅ **Authentication foundation:** JWT access & refresh tokens, secure bcrypt hashing, tenant registration, login, and `/auth/me`.
- ✅ **Tenant isolation verified:** Automated test suite proves strict data isolation between tenants.
- ✅ **Docker Compose:** Multi-container configuration for PostgreSQL 16 (pgvector), Redis 7, Backend, and Frontend.
- ✅ **Tests passing:** 5/5 automated tests passing via Pytest.
- ✅ **Local running guide for Windows:** See [docs/RUNNING_LOCALLY_WINDOWS.md](docs/RUNNING_LOCALLY_WINDOWS.md).

---

## 💻 Quick Start on Windows

See [Running Locally on Windows](docs/RUNNING_LOCALLY_WINDOWS.md) for detailed instructions.

### 1. Run Automated Backend Tests
```powershell
backend\.venv\Scripts\pytest backend\tests -v
```

### 2. Start Backend API Server
```powershell
backend\.venv\Scripts\uvicorn app.main:app --app-dir backend --reload --port 8000
```
Swagger UI: `http://localhost:8000/docs`

### 3. Start Frontend SPA
```powershell
cd frontend
npm run dev
```
Dashboard: `http://localhost:5173`
