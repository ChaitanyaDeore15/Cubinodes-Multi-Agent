# AIBOS — Agent Specifications & Behavioral Hierarchy
**Version:** 1.0.0  
**Framework:** LangGraph + Structured Outputs + Tool Calling

---

## 1. Agent Hierarchy

```mermaid
graph TD
    User["Human Operator / Executive"] -->|Submits Business Initiative| MO["Master Business Orchestrator"]
    
    subgraph Departments["Initial Department Supervisors"]
        MO --> Dept_Strat["Strategy Supervisor"]
        MO --> Dept_Fin["Finance Supervisor"]
        MO --> Dept_Mkt["Marketing Supervisor"]
        MO --> Dept_Sales["Sales Supervisor"]
        MO --> Dept_HR["Human Resources Supervisor"]
        MO --> Dept_Ops["Operations Supervisor"]
        MO --> Dept_Supp["Customer Support Supervisor"]
        MO --> Dept_Tech["Technology Supervisor"]
        MO --> Dept_Data["Data Intelligence Supervisor"]
    end

    subgraph DynamicSpecialists["Dynamic Specialist Pool (Examples)"]
        Dept_Fin --> Spec_Audit["Audit & Reconciliation Agent"]
        Dept_Mkt --> Spec_Copy["Copywriting & SEO Agent"]
        Dept_Sales --> Spec_Lead["Lead Enrichment Agent"]
        Dept_Tech --> Spec_DevOps["Infrastructure Agent"]
        Dept_Data --> Spec_SQL["SQL Analyst Agent"]
    end

    DynamicSpecialists -->|Requests Action| TG["Central Tool Gateway"]
    TG -->|Tier 3 Consequential| HITL["Human Approval Gate"]
    HITL -->|Review & Sign-off| User
```

---

## 2. Initial Department Specifications

### 2.1 Strategy Department
- **Supervisor Role:** Decomposes top-level corporate OKRs, cross-department coordination, scenario analysis.
- **Tools:** `read_strategic_plan`, `query_market_trends`, `draft_initiative`.
- **Specialist Pool:** Market Researcher, Competitive Intelligence Analyst, Portfolio Planner.

### 2.2 Finance Department
- **Supervisor Role:** Enforces fiscal compliance, checks budget availability before task approval, analyzes cash flow.
- **Tools:** `read_ledger`, `calculate_unit_economics`, `generate_financial_forecast`, `stage_payment_voucher` (Tier 3).
- **Specialist Pool:** Financial Modeler, Invoice Auditor, Cost Optimization Analyst.

### 2.3 Marketing Department
- **Supervisor Role:** Manages brand voice, campaign timelines, acquisition funnel messaging.
- **Tools:** `search_campaign_history`, `draft_blog_post`, `analyze_seo_keywords`, `stage_social_broadcast` (Tier 3).
- **Specialist Pool:** Content Strategist, Copywriter, SEO Specialist, Ad Performance Evaluator.

### 2.4 Sales Department
- **Supervisor Role:** Manages CRM lead flow, outreach sequences, sales pipeline forecasting.
- **Tools:** `query_crm_contacts`, `enrich_lead_profile`, `draft_proposal`, `update_crm_deal_stage` (Tier 2/3).
- **Specialist Pool:** Outbound SDR, Solution Engineer, Account Executive Assistant.

### 2.5 Human Resources Department
- **Supervisor Role:** Talent acquisition planning, company handbook queries, onboarding workflow setup.
- **Tools:** `read_hr_policies`, `draft_job_description`, `screen_resume_text`, `stage_employee_invite` (Tier 3).
- **Specialist Pool:** Recruiter Assistant, Compensation Analyst, Training Coordinator.

### 2.6 Operations Department
- **Supervisor Role:** Process mapping, internal SLAs, cross-department bottleneck resolution.
- **Tools:** `inspect_operational_queues`, `trigger_process_rebalance`, `generate_postmortem`.
- **Specialist Pool:** Workflow Optimizer, Inventory/Resource Forecaster, SLA Guardian.

### 2.7 Customer Support Department
- **Supervisor Role:** Ticket triage, customer satisfaction tracking, recurring issue escalation.
- **Tools:** `read_ticket_thread`, `search_knowledge_base`, `draft_ticket_reply`, `escalate_to_human_tier`.
- **Specialist Pool:** Tier 1 Resolution Agent, VIP Account Specialist, Knowledge Base Editor.

### 2.8 Technology Department
- **Supervisor Role:** Architecture evaluation, tech stack governance, security patch verification.
- **Tools:** `read_git_repository`, `run_static_analysis`, `generate_code_diff`, `stage_deployment` (Tier 3).
- **Specialist Pool:** Code Reviewer, Security Auditor, DevOps Assistant.

### 2.9 Data Intelligence Department
- **Supervisor Role:** Metric definitions, cohort tracking, self-serve SQL queries on read replicas.
- **Tools:** `query_read_replica_sql`, `generate_chart_data`, `run_anomaly_detection`.
- **Specialist Pool:** SQL Specialist, Metric Synthesizer, BI Dashboard Designer.

---

## 3. Standard Agent State Model

Every agent interacts through a strongly typed execution state:

```python
class AgentExecutionState(TypedDict):
    tenant_id: str
    task_id: str
    department_id: str
    assigned_agent_id: str
    messages: list[dict]
    memory_context: list[str]
    planned_steps: list[str]
    current_step: int
    pending_tool_call: dict | None
    human_approval_required: bool
    status: Literal["RUNNING", "WAITING_APPROVAL", "COMPLETED", "FAILED"]
```
