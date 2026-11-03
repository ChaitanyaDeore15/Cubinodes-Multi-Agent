# Running AIBOS Locally on Windows

This guide provides instructions for launching the AIBOS platform locally on a Windows development workstation.

---

## Prerequisites

1. **Python 3.11+** (Detected: Python 3.13)
2. **Node.js 20+ & npm** (Detected: Node v22.13.0)
3. *(Optional for Docker mode)* **Docker Desktop for Windows**

---

## Option 1: Native Local Run (Fastest Development Mode)

### Step 1: Backend Setup & Launch

1. Open PowerShell or Terminal in the project root:
   ```powershell
   cd "c:\Users\deore\Desktop\Cubinodes Multi Agent"
   ```

2. Activate the pre-configured Python virtual environment:
   ```powershell
   .\backend\.venv\Scripts\Activate.ps1
   ```
   *(If execution policy restricts scripts, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`)*

3. Verify tests pass:
   ```powershell
   pytest backend\tests -v
   ```

4. Launch the FastAPI backend server:
   ```powershell
   uvicorn app.main:app --app-dir backend --reload --port 8000
   ```
   - API Server: `http://localhost:8000`
   - Interactive Swagger API Documentation: `http://localhost:8000/docs`
   - Healthcheck: `http://localhost:8000/api/v1/health/ready`

---

### Step 2: Frontend Setup & Launch

1. Open a second PowerShell window:
   ```powershell
   cd "c:\Users\deore\Desktop\Cubinodes Multi Agent\frontend"
   ```

2. Start the Vite React development server:
   ```powershell
   npm run dev
   ```

3. Open your browser and navigate to:
   ```text
   http://localhost:5173
   ```

---

## Option 2: Docker Compose (Unified Containerized Stack)

When Docker Desktop for Windows is installed and running:

1. In the project root, start all services:
   ```powershell
   docker compose up --build
   ```

2. Containers deployed:
   - `aibos-postgres`: PostgreSQL 16 with `pgvector` on port `5432`
   - `aibos-redis`: Redis 7 on port `6379`
   - `aibos-backend`: FastAPI on port `8000`
   - `aibos-frontend`: React Nginx SPA on port `3000`

3. Access:
   - Web Application: `http://localhost:3000`
   - Backend API: `http://localhost:8000/docs`

---

## Verifying Phase 1 Completion Checklist

1. **Frontend status:** Visit `http://localhost:5173` — the modern executive dashboard should load with navigation, 9 initial departments, and live connection status.
2. **Backend status:** Visit `http://localhost:8000/docs` — Swagger UI shows `/auth`, `/tenants`, `/departments`, and `/health` endpoints.
3. **Database & Redis status:** View `/api/v1/health/ready` — reports active pool connectivity and latency.
4. **Tenant Isolation:** Run `backend\.venv\Scripts\pytest backend\tests -v` — all 5 isolation and authentication tests pass.
5. **Alembic Migrations:** Run `backend\.venv\Scripts\alembic -c backend\alembic.ini upgrade head --sql` — generates valid PostgreSQL DDL.
