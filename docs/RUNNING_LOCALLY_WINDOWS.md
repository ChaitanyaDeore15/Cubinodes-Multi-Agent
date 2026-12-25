# Running AIBOS Locally on Windows

This guide provides instructions for running the full AIBOS platform (Phases 1–6) locally on Windows.

---

## Prerequisites

1. **Python 3.11+** (Tested on Python 3.13)
2. **Node.js 20+ & npm** (Tested on Node v22.13)
3. *(Optional for containerized PostgreSQL/pgvector/Redis)* **Docker Desktop for Windows**

---

## Option 1: Native Local Run (SQLite Dev + Live Groq LLM)

### Step 1: Configure `.env`

Copy `.env.example` to `.env` (never commit `.env`):
```powershell
Copy-Item .env.example .env
```

For fast local dev without Docker/PostgreSQL:
```env
DATABASE_URL=sqlite+aiosqlite:///./aibos_dev.db
DEFAULT_LLM_PROVIDER=groq
DEFAULT_LLM_MODEL=qwen/qwen3.8-27b
GROQ_API_KEY=<your-groq-api-key>
GROQ_BASE_URL=https://api.groq.com/openai/v1
GROQ_DEFAULT_MODEL=qwen/qwen3.8-27b
```
*(You can also supply `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, or `OLLAMA_BASE_URL`. Without any LLM key, the orchestrator runs in honest `structural_no_llm_key` mode.)*

### Step 2: Run Backend Tests & Start FastAPI

```powershell
# Run automated backend test suite (all phases)
backend\.venv\Scripts\pytest backend\tests -v

# Start FastAPI backend server
backend\.venv\Scripts\uvicorn app.main:app --app-dir backend --reload --port 8000
```
- API Docs (Swagger UI): `http://localhost:8000/docs`
- Deep Readiness Probe: `http://localhost:8000/api/v1/health/ready`

### Step 3: Start React Frontend Control Plane

In a second PowerShell terminal:
```powershell
cd frontend
npm run dev
```
- Open `http://localhost:5173`
- Register a new organization tenant to automatically seed the 9 Departments, Master Orchestrator, 9 Department Supervisors, 3 Specialist Agents, 14 Governed Tools, and 8 Integration Adapters.

---

## Option 2: Docker Compose (PostgreSQL + pgvector + Redis)

When Docker Desktop for Windows is installed and running:
```powershell
docker compose up --build
```
Services:
- `aibos-postgres`: PostgreSQL 16 + `pgvector` on port `5432`
- `aibos-redis`: Redis 7 on port `6379`
- `aibos-backend`: FastAPI on port `8000`
- `aibos-frontend`: React + Nginx SPA on port `3000`

Run Alembic migrations inside the backend container:
```powershell
docker compose exec backend alembic upgrade head
```
This applies `001_initial` and `002_full_platform`, enabling PostgreSQL Row-Level Security policies across all 21 tenant-scoped tables.
