# AIBOS — Testing & Quality Assurance Strategy
**Version:** 1.0.0  
**Scope:** Automated Verification, Isolation Testing, and Security Validation

---

## 1. Test Pyramid & Methodology

```text
                  / \
                 /   \
                / E2E \       Playwright User Journey Tests
               /-------\
              /  Agent  \     LLM Trajectory & Policy Safety Evals
             / Evaluation\
            /-------------\
           /  Integration  \  API Endpoints, DB Migrations, Redis
          /-----------------\
         /    Tenant RLS     \ Strict Cross-Tenant Leakage Verification
        /---------------------\
       /      Unit Tests       \ Business Logic, Schema Validation, Auth
      /-------------------------\
```

---

## 2. Core Test Suites

### 2.1 Backend Unit & Integration Tests (`pytest`, `pytest-asyncio`, `httpx`)
- **Health & Readiness:** Verify `/health` and deep readiness probes.
- **Authentication:** Test user registration, password hashing (bcrypt), JWT generation, token tampering rejection, and expiration handling.
- **Tenant Isolation:**
  - Create Tenant A with User A.
  - Create Tenant B with User B.
  - Assert User A cannot read or write any record belonging to Tenant B.
  - Verify PostgreSQL RLS error triggering when `current_tenant_id` does not match.

### 2.2 Tool Gateway & Governance Tests
- **Policy Enforcement:** Confirm Tier 3 tools throw `ApprovalRequiredException` and create ticket rather than executing.
- **Idempotency:** Verify that calling the same tool with identical idempotency key returns cached output without re-executing.
- **Schema Validation:** Test rejection of malicious or malformed tool parameters.

### 2.3 Agent Evaluation (LangSmith / Custom Eval Harness)
- **Goal Completion Rate:** Percentage of business tasks successfully brought to completion.
- **Tool Selection Accuracy:** Validates whether supervisor chooses the appropriate specialist or tool.
- **Hallucination / Grounding Score:** RAG context faithfulness.
- **Adversarial Safety:** Prompt injection attacks trying to bypass HITL approval gates.

---

## 3. Continuous Integration Pipeline (GitHub Actions)
1. **Linter & Type Checker:** `ruff` and `mypy --strict` for Backend; `eslint` and `tsc --noEmit` for Frontend.
2. **Database Migration Check:** Run Alembic upgrade and downgrade against a test PostgreSQL container.
3. **Automated Test Run:** Run pytest with coverage reporting (>85% target).
4. **Container Scan:** Trivy vulnerability scan on Docker images.
