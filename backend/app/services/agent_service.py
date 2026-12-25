from typing import Any, Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.agent import AgentDefinition, AgentVersion, AgentInstance
from app.models.department import Department
from app.core.config import settings
from app.core.exceptions import EntityNotFoundException
from app.services.audit_service import AuditService


# Blueprint specifications for the Master Orchestrator, 9 Department Supervisors, and Specialist pool
DEFAULT_AGENT_BLUEPRINTS: List[Dict[str, Any]] = [
    {
        "name": "Master Business Orchestrator",
        "role_type": "MASTER",
        "department_code": None,
        "description": "Central executive orchestrator that decomposes corporate objectives into multi-department initiatives under human governance.",
        "system_prompt": (
            "You are the AIBOS Master Business Orchestrator. Decompose executive objectives into structured "
            "initiatives assigned to Department Supervisors. Retrieve shared enterprise memory before planning. "
            "Never self-authorize Tier 3 consequential external actions; route them through the Tool Gateway approval gate."
        ),
        "tools_allowed": ["search_business_memory", "list_departments", "create_internal_note"],
        "capabilities": ["goal_decomposition", "cross_department_routing", "synthesis", "governance_routing"],
    },
    # 9 Department Supervisors
    {
        "name": "Strategy Supervisor",
        "role_type": "SUPERVISOR",
        "department_code": "STRATEGY",
        "description": "Decomposes corporate OKRs, competitive benchmarks, and strategic roadmaps.",
        "system_prompt": (
            "You are the Strategy Department Supervisor. Analyze objectives against company OKRs, market position, "
            "and strategic memory. Produce structured executive recommendations and delegate specialist research."
        ),
        "tools_allowed": ["search_business_memory", "analyze_metrics_summary", "create_internal_note"],
        "capabilities": ["okr_planning", "competitive_intelligence", "scenario_analysis"],
    },
    {
        "name": "Finance Supervisor",
        "role_type": "SUPERVISOR",
        "department_code": "FINANCE",
        "description": "Oversees budgets, unit economics, invoice audits, and financial compliance.",
        "system_prompt": (
            "You are the Finance Department Supervisor. Validate budget constraints, unit economics, and ROI. "
            "Any payment voucher or external transfer MUST go through stage_payment_voucher (Tier 3 approval)."
        ),
        "tools_allowed": ["search_business_memory", "calculate_financial_metrics", "create_internal_note", "stage_payment_voucher"],
        "capabilities": ["budget_validation", "unit_economics", "forecasting", "invoice_audit"],
    },
    {
        "name": "Marketing Supervisor",
        "role_type": "SUPERVISOR",
        "department_code": "MARKETING",
        "description": "Manages brand voice, campaign planning, SEO, and external broadcast staging.",
        "system_prompt": (
            "You are the Marketing Department Supervisor. Draft campaign strategies, SEO briefs, and copy aligned "
            "with brand memory. External publishing MUST use publish_social_broadcast (Tier 3 approval)."
        ),
        "tools_allowed": ["search_business_memory", "draft_campaign_brief", "create_internal_note", "publish_social_broadcast"],
        "capabilities": ["campaign_planning", "copywriting", "seo_strategy"],
    },
    {
        "name": "Sales Supervisor",
        "role_type": "SUPERVISOR",
        "department_code": "SALES",
        "description": "Coordinates lead qualification, proposal drafts, and CRM updates.",
        "system_prompt": (
            "You are the Sales Department Supervisor. Qualify leads, draft tailored proposals, and track pipeline health. "
            "External outreach emails MUST use send_external_email (Tier 3 approval)."
        ),
        "tools_allowed": ["search_business_memory", "draft_sales_proposal", "create_internal_note", "send_external_email", "update_crm_record"],
        "capabilities": ["lead_qualification", "proposal_drafting", "pipeline_analysis"],
    },
    {
        "name": "Human Resources Supervisor",
        "role_type": "SUPERVISOR",
        "department_code": "HR",
        "description": "Manages hiring specs, policy compliance, and onboarding checklists.",
        "system_prompt": (
            "You are the Human Resources Supervisor. Draft job descriptions, onboarding plans, and answer policy "
            "questions strictly from HR memory. Sending external candidate offers requires send_external_email (Tier 3)."
        ),
        "tools_allowed": ["search_business_memory", "create_internal_note", "send_external_email"],
        "capabilities": ["recruiting", "onboarding", "policy_compliance"],
    },
    {
        "name": "Operations Supervisor",
        "role_type": "SUPERVISOR",
        "department_code": "OPERATIONS",
        "description": "Optimizes SOPs, SLAs, internal queues, and cross-team execution.",
        "system_prompt": (
            "You are the Operations Supervisor. Identify bottlenecks, design SOPs, and track operational SLAs. "
            "Escalate resource conflicts and policy risks to human operators."
        ),
        "tools_allowed": ["search_business_memory", "analyze_metrics_summary", "create_internal_note"],
        "capabilities": ["process_optimization", "sla_monitoring", "sop_generation"],
    },
    {
        "name": "Customer Support Supervisor",
        "role_type": "SUPERVISOR",
        "department_code": "SUPPORT",
        "description": "Handles ticket triage, knowledge base lookup, and response drafting.",
        "system_prompt": (
            "You are the Customer Support Supervisor. Triage issues accurately, retrieve verified KB answers, "
            "draft empathetic replies, and escalate high-severity or billing disputes. External replies require approval."
        ),
        "tools_allowed": ["search_business_memory", "create_internal_note", "send_external_email"],
        "capabilities": ["ticket_triage", "kb_synthesis", "escalation_management"],
    },
    {
        "name": "Technology Supervisor",
        "role_type": "SUPERVISOR",
        "department_code": "TECHNOLOGY",
        "description": "Oversees architecture reviews, security checks, and deployment staging.",
        "system_prompt": (
            "You are the Technology Supervisor. Review architectures, generate technical specifications and patches, "
            "and audit security posture. Production deployments MUST use trigger_deployment (Tier 3 approval)."
        ),
        "tools_allowed": ["search_business_memory", "generate_technical_spec", "create_internal_note", "trigger_deployment"],
        "capabilities": ["architecture_review", "security_audit", "devops_planning"],
    },
    {
        "name": "Data Intelligence Supervisor",
        "role_type": "SUPERVISOR",
        "department_code": "DATA",
        "description": "Produces SQL reports, KPI definitions, cohort insights, and anomaly checks.",
        "system_prompt": (
            "You are the Data Intelligence Supervisor. Translate business questions into safe read-only SQL analyses, "
            "KPI summaries, and anomaly reports. Never propose destructive SQL mutations."
        ),
        "tools_allowed": ["search_business_memory", "analyze_metrics_summary", "execute_readonly_query", "create_internal_note"],
        "capabilities": ["kpi_modeling", "readonly_sql", "anomaly_detection"],
    },
    # Core Dynamic Specialist Agents
    {
        "name": "Financial Modeler Specialist",
        "role_type": "SPECIALIST",
        "department_code": "FINANCE",
        "description": "Computes CAC, LTV, burn rate, runway, and scenario ROI models.",
        "system_prompt": "You are a Financial Modeler Specialist. Compute transparent, auditable financial metrics and unit economics.",
        "tools_allowed": ["calculate_financial_metrics", "search_business_memory", "create_internal_note"],
        "capabilities": ["unit_economics", "roi_modeling"],
    },
    {
        "name": "Copywriting & SEO Specialist",
        "role_type": "SPECIALIST",
        "department_code": "MARKETING",
        "description": "Produces conversion-focused campaign copy and structured SEO outlines.",
        "system_prompt": "You are a Copywriting & SEO Specialist. Craft clear, brand-safe copy and keyword briefs.",
        "tools_allowed": ["draft_campaign_brief", "search_business_memory", "create_internal_note"],
        "capabilities": ["copywriting", "seo_outline"],
    },
    {
        "name": "Security & Architecture Specialist",
        "role_type": "SPECIALIST",
        "department_code": "TECHNOLOGY",
        "description": "Evaluates threat models, RLS boundaries, and dependency risk.",
        "system_prompt": "You are a Security & Architecture Specialist. Review designs for OWASP, tenant isolation, and secret hygiene.",
        "tools_allowed": ["generate_technical_spec", "search_business_memory", "create_internal_note"],
        "capabilities": ["threat_modeling", "compliance_review"],
    },
]


class AgentService:
    @staticmethod
    async def seed_default_agents(db: AsyncSession, tenant_id: str) -> List[AgentInstance]:
        existing = await db.execute(
            select(AgentDefinition).where(AgentDefinition.tenant_id == tenant_id).limit(1)
        )
        if existing.scalars().first():
            return []

        dept_res = await db.execute(select(Department).where(Department.tenant_id == tenant_id))
        depts_by_code = {d.code: d for d in dept_res.scalars().all()}

        created_instances: List[AgentInstance] = []
        for bp in DEFAULT_AGENT_BLUEPRINTS:
            defn = AgentDefinition(
                tenant_id=tenant_id,
                name=bp["name"],
                role_type=bp["role_type"],
                department_code=bp["department_code"],
                description=bp["description"],
                system_prompt=bp["system_prompt"],
                model_provider=settings.DEFAULT_LLM_PROVIDER,
                model_name=settings.DEFAULT_LLM_MODEL,
                temperature=0.2,
                max_tokens=2048,
                tools_allowed=bp["tools_allowed"],
                memory_scopes=["ENTERPRISE", "DEPARTMENT"] if bp["department_code"] else ["ENTERPRISE"],
                capabilities=bp["capabilities"],
                version=1,
                is_active=True,
            )
            db.add(defn)
            await db.flush()

            version = AgentVersion(
                tenant_id=tenant_id,
                definition_id=defn.id,
                version=1,
                system_prompt=defn.system_prompt,
                model_provider=defn.model_provider,
                model_name=defn.model_name,
                temperature=defn.temperature,
                max_tokens=defn.max_tokens,
                tools_allowed=defn.tools_allowed,
                memory_scopes=defn.memory_scopes,
                change_note="Initial system blueprint seed",
            )
            db.add(version)

            dept = depts_by_code.get(bp["department_code"]) if bp["department_code"] else None
            instance = AgentInstance(
                tenant_id=tenant_id,
                definition_id=defn.id,
                department_id=dept.id if dept else None,
                instance_name=bp["name"],
                status="IDLE",
                state_memory={},
            )
            db.add(instance)
            await db.flush()

            if bp["role_type"] == "SUPERVISOR" and dept and not dept.manager_agent_id:
                dept.manager_agent_id = instance.id

            created_instances.append(instance)

        await db.flush()
        return created_instances

    @staticmethod
    async def create_agent(
        db: AsyncSession,
        *,
        tenant_id: str,
        user_id: Optional[str],
        data: Dict[str, Any],
    ) -> tuple[AgentDefinition, AgentInstance]:
        dept_id = None
        dept_code = data.get("department_code")
        if dept_code:
            dept_res = await db.execute(
                select(Department).where(
                    Department.tenant_id == tenant_id,
                    Department.code == dept_code.upper(),
                )
            )
            dept = dept_res.scalars().first()
            if dept:
                dept_id = dept.id
                dept_code = dept.code

        defn = AgentDefinition(
            tenant_id=tenant_id,
            name=data["name"],
            role_type=data.get("role_type", "SPECIALIST").upper(),
            department_code=dept_code,
            description=data.get("description"),
            system_prompt=data["system_prompt"],
            model_provider=data.get("model_provider", settings.DEFAULT_LLM_PROVIDER),
            model_name=data.get("model_name", settings.DEFAULT_LLM_MODEL),
            temperature=float(data.get("temperature", 0.2)),
            max_tokens=int(data.get("max_tokens", 2048)),
            tools_allowed=list(data.get("tools_allowed", [])),
            memory_scopes=list(data.get("memory_scopes", ["ENTERPRISE", "DEPARTMENT"])),
            capabilities=list(data.get("capabilities", [])),
            version=1,
            is_active=True,
            created_by_user_id=user_id,
        )
        db.add(defn)
        await db.flush()

        db.add(
            AgentVersion(
                tenant_id=tenant_id,
                definition_id=defn.id,
                version=1,
                system_prompt=defn.system_prompt,
                model_provider=defn.model_provider,
                model_name=defn.model_name,
                temperature=defn.temperature,
                max_tokens=defn.max_tokens,
                tools_allowed=defn.tools_allowed,
                memory_scopes=defn.memory_scopes,
                change_note=data.get("change_note") or "Initial version",
                created_by_user_id=user_id,
            )
        )

        instance = AgentInstance(
            tenant_id=tenant_id,
            definition_id=defn.id,
            department_id=dept_id,
            instance_name=data.get("instance_name") or defn.name,
            status="IDLE",
            state_memory={},
        )
        db.add(instance)
        await db.flush()

        await AuditService.log(
            db,
            tenant_id=tenant_id,
            user_id=user_id,
            action="AGENT_CREATED",
            target_entity="AgentDefinition",
            target_id=defn.id,
            diff_payload={"name": defn.name, "role_type": defn.role_type, "department_code": dept_code},
        )
        await db.commit()
        await db.refresh(defn)
        await db.refresh(instance)
        return defn, instance

    @staticmethod
    async def update_agent_create_version(
        db: AsyncSession,
        *,
        tenant_id: str,
        user_id: Optional[str],
        definition_id: str,
        updates: Dict[str, Any],
    ) -> AgentDefinition:
        res = await db.execute(
            select(AgentDefinition).where(
                AgentDefinition.id == definition_id,
                AgentDefinition.tenant_id == tenant_id,
            )
        )
        defn = res.scalars().first()
        if not defn:
            raise EntityNotFoundException("AgentDefinition", definition_id)

        for field in (
            "name",
            "description",
            "system_prompt",
            "model_provider",
            "model_name",
            "temperature",
            "max_tokens",
            "tools_allowed",
            "memory_scopes",
            "capabilities",
            "is_active",
        ):
            if field in updates and updates[field] is not None:
                setattr(defn, field, updates[field])

        defn.version = (defn.version or 1) + 1
        db.add(
            AgentVersion(
                tenant_id=tenant_id,
                definition_id=defn.id,
                version=defn.version,
                system_prompt=defn.system_prompt,
                model_provider=defn.model_provider,
                model_name=defn.model_name,
                temperature=defn.temperature,
                max_tokens=defn.max_tokens,
                tools_allowed=defn.tools_allowed,
                memory_scopes=defn.memory_scopes,
                change_note=updates.get("change_note") or f"Updated to v{defn.version}",
                created_by_user_id=user_id,
            )
        )

        await AuditService.log(
            db,
            tenant_id=tenant_id,
            user_id=user_id,
            action="AGENT_VERSION_CREATED",
            target_entity="AgentDefinition",
            target_id=defn.id,
            diff_payload={"version": defn.version, "change_note": updates.get("change_note")},
        )
        await db.commit()
        await db.refresh(defn)
        return defn

    @staticmethod
    async def rollback_agent_version(
        db: AsyncSession,
        *,
        tenant_id: str,
        user_id: Optional[str],
        definition_id: str,
        target_version: int,
    ) -> AgentDefinition:
        res = await db.execute(
            select(AgentVersion).where(
                AgentVersion.tenant_id == tenant_id,
                AgentVersion.definition_id == definition_id,
                AgentVersion.version == target_version,
            )
        )
        ver = res.scalars().first()
        if not ver:
            raise EntityNotFoundException("AgentVersion", f"{definition_id}@v{target_version}")

        return await AgentService.update_agent_create_version(
            db,
            tenant_id=tenant_id,
            user_id=user_id,
            definition_id=definition_id,
            updates={
                "system_prompt": ver.system_prompt,
                "model_provider": ver.model_provider,
                "model_name": ver.model_name,
                "temperature": ver.temperature,
                "max_tokens": ver.max_tokens,
                "tools_allowed": ver.tools_allowed,
                "memory_scopes": ver.memory_scopes,
                "change_note": f"Rollback to v{target_version}",
            },
        )
