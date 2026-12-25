# AIBOS — Universal Multi-Agent AI Business Operating System

AIBOS is a multi-tenant AI Business Operating System where a central **LangGraph Master Business Orchestrator** coordinates **9 Department Supervisors** and configurable **Specialist Agents** under strict human supervision, RBAC, PostgreSQL Row-Level Security (RLS), and a centralized **Tool Gateway**.

---

## Platform Status (v1.0.0 — Phases 1–6 Implemented)

See [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md) and [CHANGELOG.md](CHANGELOG.md) for the complete 20-module matrix and honest environment verification notes.

- **Phase 1 — Foundation:** Monorepo, FastAPI async backend, React/TypeScript/Vite SPA, JWT auth + refresh rotation, tenant isolation, Alembic migrations, Docker Compose.
- **Phase 2 — Departments & Agents:** Full department CRUD, Master + 9 Supervisors + Specialists seeded per tenant, immutable agent versioning with rollback, provider-independent LLM abstraction (**Groq**, OpenAI, Anthropic, Ollama).
- **Phase 3 — Tool Gateway & Governance:** 14 governed tools (Tier 1/2/3), prompt injection guard, SHA-256 idempotency, schema checks, agent ACLs, 6-role RBAC, Human-in-the-Loop approval tickets with payload hash & expiration, Fernet-encrypted integration adapters, tamper-evident SHA-256 audit hash chain.
- **Phase 4 — Orchestrator & WebSockets:** LangGraph `StateGraph` workflow engine, inter-agent `AgentMessage` bus, `TaskStep`/`TaskArtifact` persistence, checkpoint interruption on Tier 3 actions, resume on approval/rejection, authenticated WebSocket streaming (`/ws/tenant`, `/ws/tasks/{task_id}`).
- **Phase 5 — Shared Memory & RAG:** S3-compatible document storage (`boto3` with safe local tenant-isolated fallback), PDF/MD/TXT/CSV/JSON extraction, sliding-window chunking, hybrid dense vector + BM25 search scoped by tenant and memory tier.
- **Phase 6 — Analytics, Evaluations & SaaS:** Recharts analytics dashboard, per-department token/cost ledger, automated safety/routing/HITL evaluation suite, SaaS tiers (`STARTER`, `PRO`, `ENTERPRISE`), monthly quota enforcement, and sliding-window rate limiting.

---

## Architecture Documents

All 10 design specifications live under [`docs/architecture/`](docs/architecture/).

---

## Quick Start on Windows

See [`docs/RUNNING_LOCALLY_WINDOWS.md`](docs/RUNNING_LOCALLY_WINDOWS.md).

```powershell
# 1. Run backend test suite
backend\.venv\Scripts\pytest backend\tests -v

# 2. Start backend
backend\.venv\Scripts\uvicorn app.main:app --app-dir backend --reload --port 8000

# 3. Start frontend (new terminal)
cd frontend
npm run dev
```
