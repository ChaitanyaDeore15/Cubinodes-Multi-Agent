# AIBOS — Security Architecture & Governance
**Version:** 1.0.0  
**Compliance Standard:** Enterprise Multi-Tenant Zero-Trust AI

---

## 1. Core Security Tenets

1. **Never Trust an LLM Output:** An LLM cannot authorize its own actions, bypass rate limits, or self-approve consequential tasks.
2. **PostgreSQL Row-Level Security (Defense in Depth):** Even if an application bug omits tenant filters in code, the database kernel strictly enforces isolation at the row level.
3. **No Direct Tool Invocation:** All tools are routed through a sandboxed, central **Tool Gateway** that validates schema, checks RBAC, checks Tier classification, checks idempotency, and logs before/after payloads.
4. **Human-in-the-Loop as a Cryptographic Gate:** Consequential actions freeze workflow execution until signed off by a human user with appropriate role scopes.

---

## 2. RBAC Matrix

| Role | Read Data | Submit Tasks | Approve Tier 2 Actions | Approve Tier 3 Actions | Configure Agents | Manage Tenants |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **SUPER_ADMIN** | Yes (All) | Yes | Yes | Yes | Yes | Yes |
| **TENANT_ADMIN** | Yes (Tenant) | Yes | Yes | Yes | Yes | Yes (Tenant Only) |
| **DEPT_HEAD** | Yes (Dept) | Yes | Yes | Yes (Dept Scope) | Yes (Dept Scope) | No |
| **AGENT_OPERATOR**| Yes (Tasks) | Yes | Yes | No | No | No |
| **AUDITOR** | Yes (Audit Logs)| No | No | No | No | No |
| **VIEWER** | Yes (Read Only) | No | No | No | No | No |

---

## 3. Tool Gateway & Three-Tier Action Model

```mermaid
flowchart TD
    Agent["Specialist Agent / Supervisor"] -->|Proposes Tool Call| TG["Central Tool Gateway"]
    TG -->|1. Validate Input Schema & Sanitize| Val{"Schema Valid?"}
    Val -- No --> FailSchema["Return Validation Error to Agent"]
    Val -- Yes --> TierCheck{"Determine Action Tier"}

    TierCheck -- "Tier 1: Read-Only" --> ExecSafe["Execute in Sandbox & Cache"]
    TierCheck -- "Tier 2: Reversible" --> ExecAudit["Execute & Write Audit Log"]
    TierCheck -- "Tier 3: Consequential" --> Checkpoint["Create Approval Ticket & Freeze Graph"]

    Checkpoint --> HumanPrompt["Surface Ticket on UI with Diff"]
    HumanPrompt --> UserChoice{"User Decision"}
    UserChoice -- Approved --> ResumeGraph["Resume Agent Graph & Execute"]
    UserChoice -- Rejected / Expired --> AbortAction["Cancel Action & Inform Agent"]

    ExecSafe --> ReturnResult["Return Tool Result to Agent"]
    ExecAudit --> ReturnResult
    ResumeGraph --> ReturnResult
```

### Action Tiers Defined
- **Tier 1 (Read-Only):**
  - Search documents, fetch customer profile, compute analytics.
  - Zero external state mutations. Safe for automated execution.
- **Tier 2 (Internal Reversible):**
  - Store agent scratchpad memory, draft internal note, calculate financial formula.
  - Minimal blast radius. Executed automatically with structured audit entry.
- **Tier 3 (Consequential External):**
  - Send email/SMS to external customers, initiate wire transfer/payment, execute database `UPDATE/DELETE`, publish social media post, deploy server configuration.
  - **MANDATORY HUMAN APPROVAL.** Execution state is serialized to PostgreSQL checkpoint; agent halts until approval ticket is resolved.

---

## 4. Prompt Injection & Adversarial Defense

1. **Input Cleansing & Delimiter Framing:** User inputs and untrusted retrieved documents are strictly bounded using XML-style delimiters (e.g. `<user_untrusted_input>...</user_untrusted_input>`).
2. **System Prompt Immutability:** System instructions are separated into a privileged system prompt track that cannot be overridden by user messages or tool outputs.
3. **Structured Outputs Enforcement:** Agents must output structured Pydantic schemas. Free-form text cannot directly trigger tool calls or state modifications.
4. **Tool Parameter Whitelisting:** Tool Gateway re-validates tool parameters with Pydantic schemas before invocation, rejecting parameter tampering.

---

## 5. Secret Management & Credential Isolation

- LLM API keys and tenant integration tokens (e.g., Salesforce, Slack, Stripe) are encrypted at rest using AES-256-GCM.
- Secrets are never surfaced in agent prompts, logs, or error responses.
- Agents receive abstract tool interfaces; the backend Tool Gateway injects credentials at the adapter boundary.
