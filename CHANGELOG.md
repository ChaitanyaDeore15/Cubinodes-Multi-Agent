# CHANGELOG — AIBOS Platform

All notable changes to the Universal Multi-Agent AI Business Operating System (AIBOS) project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [0.1.0] - 2026-11-03

### Added
- **System Architecture & Design Baseline**:
  - `docs/architecture/01_system_architecture.md`: C4 Container diagram, 20-module subsystem breakdown.
  - `docs/architecture/02_directory_structure.md`: Complete Monorepo directory tree.
  - `docs/architecture/03_database_er_diagram.md`: Full relational ER diagram with pgvector and PostgreSQL Row-Level Security (RLS) rules.
  - `docs/architecture/04_api_contracts.md`: RESTful JSON API contracts and WebSocket event schema.
  - `docs/architecture/05_agent_specifications.md`: Master Orchestrator, 9 Department Supervisors, Dynamic Specialist Agents, and Agent State model.
  - `docs/architecture/06_security_architecture.md`: Zero-Trust AI governance, 3-tier action model, RBAC matrix, prompt injection defenses, secret management.
  - `docs/architecture/07_workflow_execution_design.md`: LangGraph StateGraph engine, state checkpointing, HITL pause/resumption, Redis pub/sub.
  - `docs/architecture/08_phased_roadmap.md`: 6-Phase Engineering Roadmap.
  - `docs/architecture/09_testing_strategy.md`: Test pyramid, tenant isolation verification, tool gateway tests, agent evaluation.
  - `docs/architecture/10_dependency_graph.md`: Development task DAG.
  - `docs/RUNNING_LOCALLY_WINDOWS.md`: Complete guide for running AIBOS on Windows.
- **Phase 1: Foundation Implementation**:
  - Monorepo directory initialization (`backend/`, `frontend/`, `docker/`, `docs/`).
  - FastAPI asynchronous backend with Pydantic v2 settings.
  - SQLAlchemy async engine with PostgreSQL and fallback support for local testing.
  - Redis cache and pub/sub provider with in-memory fallback.
  - Database schema: `Tenant`, `User`, `Department`, `AuditLog`.
  - Alembic migrations setup.
  - JWT Authentication (Registration, Login, Me, Token Refresh) and Argon2/Bcrypt password hashing.
  - Tenant Context Middleware injecting tenant ID into requests and RLS session variables.
  - Health and deep readiness check endpoints (`/health`, `/health/ready`).
  - React 19 + TypeScript + Vite frontend with Tailwind CSS and Lucide icons.
  - Modern Business Dashboard with live backend/DB/Redis status indicators, tenant selector, and department overview.
  - Automated test suite verifying health, authentication, and tenant isolation.
  - Multi-container `docker-compose.yml` for PostgreSQL (pgvector), Redis, Backend, and Frontend.
