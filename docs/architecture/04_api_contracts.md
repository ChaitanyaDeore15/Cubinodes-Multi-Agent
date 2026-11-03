# AIBOS — API Contract & Endpoint Specifications
**Version:** 1.0.0  
**Format:** RESTful JSON + WebSocket Streaming  
**Base URL:** `/api/v1`

---

## 1. Global Standards & Envelope Formats

### 1.1 Success Response Envelope
```json
{
  "success": true,
  "data": { ... },
  "meta": {
    "timestamp": "2026-11-03T01:50:00Z",
    "request_id": "req_01h...uuid"
  }
}
```

### 1.2 Error Response Envelope
```json
{
  "success": false,
  "error": {
    "code": "PERMISSION_DENIED",
    "message": "User lacks approval authorization for Tier 3 financial tool execution.",
    "details": {}
  },
  "meta": {
    "timestamp": "2026-11-03T01:50:00Z",
    "request_id": "req_01h...uuid"
  }
}
```

---

## 2. Core Endpoint Specifications

### 2.1 System & Health Checks
- `GET /health`  
  *Description:* Fast liveness probe for load balancers.  
  *Response:* `{"status": "ok", "version": "1.0.0"}`

- `GET /health/ready`  
  *Description:* Deep readiness probe checking active connections to PostgreSQL and Redis.  
  *Response:*
  ```json
  {
    "status": "ready",
    "database": {"connected": true, "latency_ms": 1.2},
    "redis": {"connected": true, "latency_ms": 0.4}
  }
  ```

### 2.2 Authentication & Authorization (`/auth`)
- `POST /auth/register`  
  *Request:*
  ```json
  {
    "tenant_name": "Acme Corp",
    "tenant_slug": "acme",
    "email": "ceo@acme.com",
    "password": "SecurePassword123!",
    "full_name": "Jane Doe"
  }
  ```
  *Response:* Creates initial tenant and Super Admin user. Returns JWT Access and Refresh tokens.

- `POST /auth/login`  
  *Request:* `{"email": "...", "password": "...", "tenant_slug": "acme"}`  
  *Response:* Access token, Refresh token, User profile, Tenant context.

- `GET /auth/me`  
  *Headers:* `Authorization: Bearer <jwt>`  
  *Response:* Current authenticated user, tenant details, and role permissions.

### 2.3 Multi-Tenant Management (`/tenants`)
- `GET /tenants/current`  
  *Description:* Return active tenant profile and quotas.
- `PATCH /tenants/current/settings`  
  *Description:* Update tenant operational settings, LLM provider defaults, and approval rules.

### 2.4 Department Management (`/departments`)
- `GET /departments`  
  *Description:* List all active departments (Strategy, Finance, Sales, HR, etc.) with supervisor status.
- `POST /departments`  
  *Description:* Provision a new custom business department.

### 2.5 Agent Registry & Configuration (`/agents`)
- `GET /agents`  
  *Description:* List registered agents with their versions, assigned department, and tool capabilities.
- `POST /agents`  
  *Description:* Configure a new specialist agent (system prompt, temperature, tools allowed).

### 2.6 Task Execution & Orchestration (`/tasks`)
- `POST /tasks`  
  *Request:*
  ```json
  {
    "title": "Analyze Q2 Competitor Pricing",
    "department_id": "uuid...",
    "priority": "HIGH",
    "input_parameters": {
      "competitors": ["CorpA", "CorpB"],
      "focus_metrics": ["ARR", "Churn"]
    }
  }
  ```
- `GET /tasks/{task_id}`  
  *Description:* Retrieve task execution state, steps, tool invocations, and generated business artifacts.

### 2.7 Human-in-the-Loop Governance (`/approvals`)
- `GET /approvals/pending`  
  *Description:* Retrieve list of pending Tier 3 consequential tool executions requiring human sign-off.
- `POST /approvals/{ticket_id}/decision`  
  *Request:*
  ```json
  {
    "decision": "APPROVED",
    "reason": "Verified pricing adjustment against Q3 financial target."
  }
  ```
  *Behavior:* Resumes the paused LangGraph workflow via Redis checkpoint event.

---

## 3. Real-Time WebSocket Streaming API

- `WS /ws/tasks/{task_id}`  
  *Events Pushed:*
  - `agent_thought`: Real-time reasoning chunk.
  - `tool_call_started`: Name and parameters of invoked tool.
  - `approval_required`: Notification that human approval is blocking execution.
  - `task_completed`: Final business artifact output.
