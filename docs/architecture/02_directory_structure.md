# AIBOS — Monorepo Directory Structure
**Version:** 1.0.0  
**Scope:** Complete Directory Layout for Multi-Tenant Multi-Agent Platform

---

```text
aibos-platform/
├── .github/                               # CI/CD Workflows, issue templates, linter actions
│   └── workflows/
│       ├── backend-ci.yml                 # Pytest, ruff lint, mypy typecheck
│       ├── frontend-ci.yml                # Vitest, ESLint, TypeScript check, build
│       └── docker-build.yml               # Container verification & vulnerability scans
│
├── docs/                                  # Comprehensive System Documentation
│   ├── architecture/                      # Architectural designs & specifications
│   │   ├── 01_system_architecture.md      # Core C4 & system breakdown
│   │   ├── 02_directory_structure.md      # This file
│   │   ├── 03_database_er_diagram.md      # Entity Relationship diagram & schema
│   │   ├── 04_api_contracts.md            # OpenAPI specifications & contract rules
│   │   ├── 05_agent_specifications.md     # Agent personas, prompts & lifecycle
│   │   ├── 06_security_architecture.md    # RLS, RBAC, Governance & Tool Gateway
│   │   ├── 07_workflow_execution_design.md# LangGraph state machine & HITL
│   │   ├── 08_phased_roadmap.md           # 6-phase engineering roadmap
│   │   ├── 09_testing_strategy.md         # Unit, integration, e2e & agent eval
│   │   └── 10_dependency_graph.md         # Development dependency DAG
│   └── RUNNING_LOCALLY_WINDOWS.md         # Windows setup & execution guide
│
├── backend/                               # FastAPI Application Core
│   ├── alembic/                           # Database migration scripts
│   │   ├── versions/                      # Migration version files
│   │   ├── env.py                         # Alembic environment configuration
│   │   └── script.py.mako                 # Migration template
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                        # FastAPI application entrypoint & lifespan
│   │   ├── core/                          # Cross-cutting foundational modules
│   │   │   ├── __init__.py
│   │   │   ├── config.py                  # Pydantic BaseSettings environment config
│   │   │   ├── database.py                # Async SQLAlchemy engine & session factory
│   │   │   ├── redis.py                   # Redis client & fallback cache provider
│   │   │   ├── security.py                # Password hashing, JWT creation & decoding
│   │   │   ├── tenant_context.py          # ContextVar & RLS tenant isolation injection
│   │   │   └── exceptions.py              # Custom domain exceptions & HTTP handlers
│   │   ├── models/                        # SQLAlchemy ORM declarative models
│   │   │   ├── __init__.py
│   │   │   ├── base.py                    # Base audit columns (id, created_at, updated_at)
│   │   │   ├── tenant.py                  # Tenant, TenantSettings, Subscriptions
│   │   │   ├── user.py                    # User, UserRole, Session
│   │   │   ├── department.py              # Department, DepartmentMember
│   │   │   ├── agent.py                   # AgentDefinition, AgentInstance, AgentState
│   │   │   ├── task.py                    # Task, TaskStep, TaskArtifact
│   │   │   ├── workflow.py                # WorkflowDefinition, WorkflowExecution
│   │   │   ├── tool.py                    # ToolDefinition, ToolExecutionRequest
│   │   │   ├── approval.py                # HumanApprovalTicket, ApprovalHistory
│   │   │   ├── memory.py                  # BusinessMemoryChunk, VectorEmbedding
│   │   │   └── audit.py                   # Immutable AuditLog entry
│   │   ├── schemas/                       # Pydantic v2 validation & response DTOs
│   │   │   ├── __init__.py
│   │   │   ├── auth.py                    # LoginRequest, RegisterRequest, TokenResponse
│   │   │   ├── tenant.py                  # TenantCreate, TenantResponse, TenantUpdate
│   │   │   ├── user.py                    # UserCreate, UserResponse, UserRoleUpdate
│   │   │   ├── department.py              # DepartmentCreate, DepartmentResponse
│   │   │   ├── agent.py                   # AgentCreate, AgentConfig, AgentResponse
│   │   │   ├── task.py                    # TaskSubmit, TaskStatusResponse
│   │   │   ├── approval.py                # ApprovalDecision, ApprovalDetailResponse
│   │   │   └── common.py                  # Standard API Response envelopes & pagination
│   │   ├── api/                           # REST Endpoints (Versioned)
│   │   │   ├── __init__.py
│   │   │   └── v1/
│   │   │       ├── __init__.py
│   │   │       ├── router.py              # Unified v1 APIRouter aggregator
│   │   │       ├── health.py              # Liveness, readiness, DB & Redis checks
│   │   │       ├── auth.py                # Register, login, refresh, profile endpoints
│   │   │       ├── tenants.py             # Tenant creation, settings & switching
│   │   │       ├── departments.py         # Department CRUD & supervisor binding
│   │   │       ├── agents.py              # Agent registry, prompt tuning & activation
│   │   │       ├── tasks.py               # Task submission, streaming & results
│   │   │       ├── approvals.py           # HITL approval queues & decision submission
│   │   │       ├── tools.py               # Tool catalog & execution simulation
│   │   │       └── audit.py               # Compliance audit trail queries
│   │   ├── services/                      # Pure Business Logic Layer
│   │   │   ├── __init__.py
│   │   │   ├── auth_service.py            # Authentication & token verification logic
│   │   │   ├── tenant_service.py          # Organization onboarding & RLS setup
│   │   │   ├── department_service.py      # Department hierarchy & supervisor assignment
│   │   │   ├── agent_service.py           # Agent lifecycle, memory initialization
│   │   │   ├── task_service.py            # Task queueing, routing & status updates
│   │   │   └── audit_service.py           # Asynchronous audit log writing
│   │   ├── ai/                            # Multi-Agent Orchestration & Engine
│   │   │   ├── __init__.py
│   │   │   ├── llm_provider.py            # Provider-independent LLM factory (OpenAI, Anthropic, Ollama)
│   │   │   ├── orchestrator.py            # Master LangGraph business orchestrator
│   │   │   ├── state.py                   # Global workflow state definition (TypedDict)
│   │   │   ├── supervisors/               # Department Supervisor graph nodes
│   │   │   │   ├── __init__.py
│   │   │   │   ├── strategy.py
│   │   │   │   ├── finance.py
│   │   │   │   ├── marketing.py
│   │   │   │   ├── sales.py
│   │   │   │   ├── hr.py
│   │   │   │   ├── operations.py
│   │   │   │   ├── support.py
│   │   │   │   ├── technology.py
│   │   │   │   └── data.py
│   │   │   ├── specialists/               # Configurable dynamic specialist agents
│   │   │   │   ├── __init__.py
│   │   │   │   └── factory.py             # Specialist agent constructor
│   │   │   ├── gateway/                   # Tool Gateway & Policy Enforcement
│   │   │   │   ├── __init__.py
│   │   │   │   ├── gateway.py             # Central tool execution router & interceptor
│   │   │   │   ├── policy.py              # Action classification & tier resolver
│   │   │   │   └── registry.py            # Registered tool function catalog
│   │   │   └── memory/                    # Business Memory & Retrieval
│   │   │       ├── __init__.py
│   │   │       ├── vector_store.py        # pgvector interface & embedding generation
│   │   │       └── retriever.py           # Hybrid dense/sparse search
│   │   └── websockets/                    # Real-time Streaming
│   │       ├── __init__.py
│   │       └── connection_manager.py      # Room-based WebSocket manager (Agent thoughts/events)
│   ├── tests/                             # Automated Test Suite
│   │   ├── __init__.py
│   │   ├── conftest.py                    # Pytest fixtures, test DB, async client setup
│   │   ├── test_health.py                 # Health & readiness tests
│   │   ├── test_auth.py                   # Registration, login & JWT security tests
│   │   ├── test_tenants.py                # Tenant creation & data isolation tests
│   │   └── test_security_rls.py           # Strict multi-tenant cross-talk rejection tests
│   ├── alembic.ini                        # Alembic configuration file
│   ├── pyproject.toml                     # Poetry/Pip project dependencies & tool configs
│   ├── requirements.txt                   # Production & development pip requirements
│   └── Dockerfile                         # Production-grade Python multi-stage Dockerfile
│
├── frontend/                              # React 19 + TypeScript + Vite SPA
│   ├── public/                            # Static assets, icons, logos
│   ├── src/
│   │   ├── api/                           # Axios / Fetch client & typed API endpoints
│   │   │   ├── client.ts                  # Configured HTTP client with auth interceptor
│   │   │   ├── auth.ts                    # Auth API methods
│   │   │   ├── tenants.ts                 # Tenant API methods
│   │   │   ├── departments.ts             # Department API methods
│   │   │   └── health.ts                  # Healthcheck API methods
│   │   ├── components/                    # Reusable React UI Components
│   │   │   ├── ui/                        # Atomic shadcn/ui components (Button, Card, Dialog, etc.)
│   │   │   ├── layout/                    # AppShell, Sidebar, Header, TenantSwitcher
│   │   │   ├── common/                    # StatusBadge, ErrorBoundary, LoadingSpinner
│   │   │   └── dashboard/                 # SystemMetrics, ActiveWorkforce, PendingApprovals
│   │   ├── contexts/                      # React Context providers (WebSocket, Theme)
│   │   ├── hooks/                         # Custom React hooks (useAuth, useTenant, useWebSocket)
│   │   ├── pages/                         # Route Page components
│   │   │   ├── auth/                      # LoginPage, RegisterPage
│   │   │   ├── DashboardPage.tsx          # Master Business Dashboard
│   │   │   ├── DepartmentsPage.tsx        # Department status & workforce overview
│   │   │   ├── AgentsPage.tsx             # Agent registry & live monitoring
│   │   │   ├── TasksPage.tsx              # Task execution console & history
│   │   │   ├── ApprovalsPage.tsx          # Human-in-the-loop governance queue
│   │   │   ├── MemoryPage.tsx             # Shared business memory & document explorer
│   │   │   ├── AuditPage.tsx              # Compliance audit log viewer
│   │   │   └── SettingsPage.tsx           # Tenant settings & integration keys
│   │   ├── stores/                        # Zustand global state stores
│   │   │   ├── authStore.ts               # User auth token, credentials & active profile
│   │   │   └── tenantStore.ts             # Active tenant context & switching
│   │   ├── types/                         # TypeScript interfaces & DTO definitions
│   │   │   ├── auth.ts
│   │   │   ├── tenant.ts
│   │   │   └── api.ts
│   │   ├── App.tsx                        # Main Router & QueryClientProvider setup
│   │   ├── index.css                      # Tailwind CSS v4 / utilities
│   │   └── main.tsx                       # React DOM root entrypoint
│   ├── index.html                         # SPA HTML entry point
│   ├── package.json                       # Frontend dependencies & scripts
│   ├── tsconfig.json                      # Strict TypeScript compiler options
│   ├── vite.config.ts                     # Vite bundler configuration & proxy
│   └── Dockerfile                         # Multi-stage NGINX production Dockerfile
│
├── docker/                                # Docker Compose & Infrastructure Config
│   ├── postgres/
│   │   └── init.sql                       # Postgres initialization (pgvector & RLS extensions)
│   ├── redis/
│   │   └── redis.conf                     # Production-tuned Redis configuration
│   └── nginx/
│       └── default.conf                   # Reverse proxy configuration
│
├── docker-compose.yml                     # Unified multi-service local & cloud compose file
├── .env.example                           # Documented template environment configuration
├── CHANGELOG.md                           # Version & milestone release notes
└── IMPLEMENTATION_STATUS.md               # Active module delivery & verification checklist
```
