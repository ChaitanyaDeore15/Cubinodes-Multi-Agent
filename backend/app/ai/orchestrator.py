import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, TypedDict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.prompt_guard import scan_text, wrap_untrusted
from app.core.exceptions import PromptInjectionDetectedException, ProviderNotConfiguredException
from app.core.config import settings
from app.models.agent import AgentDefinition, AgentInstance
from app.models.approval import ApprovalTicket
from app.models.department import Department
from app.models.task import AgentMessage, Task, TaskArtifact, TaskStep
from app.models.tenant import Tenant
from app.models.workflow import WorkflowExecution
from app.ai.llm_provider import LLMProviderRouter
from app.ai.memory.retriever import HybridMemoryRetriever
from app.ai.gateway.gateway import ToolGateway
from app.services.audit_service import AuditService
from app.services.quota_service import QuotaService
from app.websockets.connection_manager import ws_manager


DEPARTMENT_KEYWORDS: Dict[str, List[str]] = {
    "STRATEGY": ["strategy", "okr", "roadmap", "competitor", "market", "vision", "expansion", "pricing"],
    "FINANCE": ["budget", "finance", "invoice", "payment", "pay ", "cost", "revenue", "roi", "runway", "cash", "expense", "voucher"],
    "MARKETING": ["marketing", "campaign", "seo", "blog", "content", "social", "broadcast", "brand", "launch", "ad "],
    "SALES": ["sales", "lead", "crm", "deal", "proposal", "outreach", "email", "customer pitch", "pipeline", "hubspot"],
    "HR": ["hire", "hiring", "recruit", "resume", "job description", "onboarding", "employee", "hr ", "policy", "candidate"],
    "OPERATIONS": ["operation", "sop", "sla", "process", "bottleneck", "workflow", "logistics", "vendor", "queue"],
    "SUPPORT": ["support", "ticket", "refund", "complaint", "csat", "helpdesk", "escalation", "customer issue"],
    "TECHNOLOGY": ["tech", "architecture", "code", "deploy", "deployment", "security", "api", "database", "bug", "ci/cd", "github"],
    "DATA": ["data", "sql", "analytics", "metric", "dashboard", "forecast", "cohort", "anomaly", "kpi", "report"],
}


def detect_departments(text: str, explicit_code: Optional[str] = None) -> List[str]:
    if explicit_code:
        return [explicit_code.upper()]
    lower = f" {text.lower()} "
    matched: List[str] = []
    for code, keywords in DEPARTMENT_KEYWORDS.items():
        if any(kw in lower for kw in keywords):
            matched.append(code)
    return matched[:3] if matched else ["STRATEGY", "OPERATIONS"]


def detect_tier3_action(text: str, input_params: Dict[str, Any]) -> Optional[tuple[str, Dict[str, Any]]]:
    """Detects requested consequential Tier 3 actions so they MUST route to human approval."""
    explicit_tool = input_params.get("requested_tier3_tool")
    if explicit_tool:
        return str(explicit_tool), dict(input_params.get("tool_params") or {})

    lower = text.lower()
    if any(k in lower for k in ("send email", "send external email", "email the", "email to", "email external", "send outreach")):
        return (
            "send_external_email",
            {
                "to": str(input_params.get("to") or "external-recipient@example.com"),
                "subject": str(input_params.get("subject") or "AIBOS Approved Communication"),
                "body": str(input_params.get("body") or text[:500]),
            },
        )
    if any(k in lower for k in ("pay ", "payment voucher", "transfer funds", "wire ", "pay invoice")):
        return (
            "stage_payment_voucher",
            {
                "vendor": str(input_params.get("vendor") or "Specified Vendor"),
                "amount_usd": float(input_params.get("amount_usd") or 1000.0),
                "memo": str(input_params.get("memo") or text[:240]),
            },
        )
    if any(k in lower for k in ("publish post", "social broadcast", "announce publicly", "post to slack")):
        return (
            "publish_social_broadcast",
            {
                "channel": str(input_params.get("channel") or "#announcements"),
                "message": str(input_params.get("message") or text[:500]),
            },
        )
    if any(k in lower for k in ("deploy to production", "trigger deployment", "release to prod")):
        return (
            "trigger_deployment",
            {
                "service": str(input_params.get("service") or "aibos-core"),
                "version": str(input_params.get("version") or "latest"),
            },
        )
    if any(k in lower for k in ("update crm", "change deal stage", "close deal")):
        return (
            "update_crm_record",
            {
                "deal_id": str(input_params.get("deal_id") or "DEAL-UNSPECIFIED"),
                "stage": str(input_params.get("stage") or "CLOSED_WON"),
            },
        )
    return None


class OrchestratorState(TypedDict, total=False):
    tenant_id: str
    task_id: str
    title: str
    description: str
    routed_departments: List[str]
    memory_matches: List[Dict[str, Any]]
    department_outputs: List[Dict[str, Any]]
    pending_ticket_id: Optional[str]
    execution_engine: str
    llm_mode: str
    total_tokens: int
    estimated_cost_usd: float
    step_counter: int
    status: str
    final_summary: str


class MasterOrchestrator:
    """Hierarchical multi-agent orchestrator built on LangGraph StateGraph with HITL checkpointing."""

    @staticmethod
    async def run_task(
        db: AsyncSession,
        *,
        tenant: Tenant,
        task: Task,
        user_id: Optional[str],
        actor_name: str,
    ) -> Task:
        start_time = time.time()
        await QuotaService.enforce_quota(db, tenant, "tasks", increment=1)

        # Prompt injection inspection on task title & description
        guard = scan_text(f"{task.title}\n{task.description}")
        if not guard.is_safe and settings.PROMPT_INJECTION_BLOCKING:
            task.status = "FAILED"
            task.error_message = f"Blocked by prompt injection guard: {', '.join(guard.matched_rules)}"
            await AuditService.log(
                db,
                tenant_id=tenant.id,
                user_id=user_id,
                actor_type="SYSTEM",
                actor_name="PromptGuard",
                action="TASK_PROMPT_INJECTION_BLOCKED",
                target_entity="Task",
                target_id=task.id,
                diff_payload={"matched_rules": guard.matched_rules, "risk_score": guard.risk_score},
                commit=True,
            )
            raise PromptInjectionDetectedException(guard.matched_rules)

        # Create persistent workflow execution record
        wf_exec = WorkflowExecution(
            tenant_id=tenant.id,
            task_id=task.id,
            engine_type="langgraph",
            status="RUNNING",
            current_node="initialize",
            checkpoint_state={},
            started_at=datetime.now(timezone.utc),
        )
        db.add(wf_exec)
        task.status = "RUNNING"
        await db.commit()

        # Resolve explicit department code if provided
        explicit_dept_code: Optional[str] = None
        if task.department_id:
            d_res = await db.execute(
                select(Department).where(Department.id == task.department_id, Department.tenant_id == tenant.id)
            )
            dept = d_res.scalars().first()
            if dept:
                explicit_dept_code = dept.code

        state: OrchestratorState = {
            "tenant_id": tenant.id,
            "task_id": task.id,
            "title": task.title,
            "description": task.description,
            "routed_departments": [],
            "memory_matches": [],
            "department_outputs": [],
            "pending_ticket_id": None,
            "execution_engine": "langgraph",
            "llm_mode": "llm_live",
            "total_tokens": 0,
            "estimated_cost_usd": 0.0,
            "step_counter": 0,
            "status": "RUNNING",
            "final_summary": "",
        }

        async def _record_step(
            agent_name: str,
            step_type: str,
            thought: str,
            *,
            dept_code: Optional[str] = None,
            tool_call: Optional[Dict[str, Any]] = None,
            tool_result: Optional[Dict[str, Any]] = None,
            status: str = "COMPLETED",
        ) -> TaskStep:
            state["step_counter"] = state.get("step_counter", 0) + 1
            step = TaskStep(
                tenant_id=tenant.id,
                task_id=task.id,
                agent_name=agent_name,
                department_code=dept_code,
                step_number=state["step_counter"],
                step_type=step_type,
                thought_process=thought,
                tool_call=tool_call,
                tool_result=tool_result,
                status=status,
            )
            db.add(step)
            await db.flush()
            await ws_manager.emit_task_event(
                tenant.id,
                task.id,
                "agent_thought" if step_type in ("PLAN", "THOUGHT", "SYNTHESIS") else step_type.lower(),
                {
                    "step_number": step.step_number,
                    "agent_name": agent_name,
                    "department_code": dept_code,
                    "thought": thought,
                    "status": status,
                },
            )
            return step

        # Node implementations
        async def node_initialize(s: OrchestratorState) -> OrchestratorState:
            wf_exec.current_node = "initialize"
            await _record_step(
                "Master Business Orchestrator",
                "PLAN",
                f"Initialized task '{task.title}' (priority: {task.priority}). Prompt injection scan passed.",
            )
            return s

        async def node_retrieve_memory(s: OrchestratorState) -> OrchestratorState:
            wf_exec.current_node = "retrieve_memory"
            matches = await HybridMemoryRetriever.search(
                db,
                tenant_id=tenant.id,
                query=f"{task.title} {task.description}",
                top_k=4,
                scopes=["ENTERPRISE", "DEPARTMENT"],
                department_id=task.department_id,
            )
            s["memory_matches"] = matches
            await _record_step(
                "Master Business Orchestrator",
                "MEMORY_RETRIEVAL",
                f"Retrieved {len(matches)} relevant shared business memory chunk(s) via hybrid vector+BM25 search.",
                tool_call={"tool": "search_business_memory", "query": task.title},
                tool_result={"match_count": len(matches), "sources": [m["document_title"] for m in matches]},
            )
            return s

        async def node_route(s: OrchestratorState) -> OrchestratorState:
            wf_exec.current_node = "route_departments"
            routed = detect_departments(f"{task.title} {task.description}", explicit_dept_code)
            s["routed_departments"] = routed

            for code in routed:
                msg = AgentMessage(
                    tenant_id=tenant.id,
                    task_id=task.id,
                    from_agent_name="Master Business Orchestrator",
                    to_agent_name=f"{code.title()} Supervisor",
                    department_code=code,
                    message_type="DELEGATION",
                    payload={"objective": task.title, "description": task.description},
                )
                db.add(msg)
            await db.flush()

            await _record_step(
                "Master Business Orchestrator",
                "HANDOFF",
                f"Decomposed initiative and routed to department supervisor(s): {', '.join(routed)}.",
            )
            return s

        async def node_supervisors(s: OrchestratorState) -> OrchestratorState:
            wf_exec.current_node = "department_supervisors"
            outputs: List[Dict[str, Any]] = []
            provider_status = await LLMProviderRouter.get_provider_status(db, tenant.id)

            context_block = "\n".join(
                f"- [{m['document_title']}] {m['chunk_text'][:220]}"
                for m in s.get("memory_matches", [])
            ) or "No matching business memory documents uploaded yet."
            safe_context = wrap_untrusted("retrieved_document", context_block)
            safe_objective = wrap_untrusted("user_untrusted_input", f"{task.title}\n{task.description}")

            for code in s.get("routed_departments", []):
                # Load department supervisor blueprint if available
                ag_res = await db.execute(
                    select(AgentInstance, AgentDefinition)
                    .join(AgentDefinition, AgentInstance.definition_id == AgentDefinition.id)
                    .where(
                        AgentInstance.tenant_id == tenant.id,
                        AgentDefinition.role_type == "SUPERVISOR",
                        AgentDefinition.department_code == code,
                    )
                    .limit(1)
                )
                row = ag_res.first()
                agent_inst, agent_def = (row[0], row[1]) if row else (None, None)
                sup_name = agent_def.name if agent_def else f"{code.title()} Supervisor"
                sys_prompt = agent_def.system_prompt if agent_def else f"You are the {code} Supervisor in AIBOS."

                analysis_text = ""
                mode_used = "llm_live"

                if provider_status["any_configured"]:
                    # Select configured provider cleanly (respect agent preference if configured, else fallback to default/active)
                    chosen_prov = agent_def.model_provider if agent_def else settings.DEFAULT_LLM_PROVIDER
                    chosen_model = agent_def.model_name if agent_def else settings.DEFAULT_LLM_MODEL
                    prov_map = provider_status.get("providers", {})
                    if not prov_map.get(chosen_prov, {}).get("configured"):
                        for candidate in ("groq", "openai", "anthropic", "ollama"):
                            if prov_map.get(candidate, {}).get("configured"):
                                chosen_prov = candidate
                                chosen_model = prov_map[candidate].get("default_model") or settings.DEFAULT_LLM_MODEL
                                break
                    try:
                        llm_res = await LLMProviderRouter.generate(
                            db,
                            tenant_id=tenant.id,
                            provider=chosen_prov,
                            model_name=chosen_model,
                            system_prompt=sys_prompt,
                            user_prompt=f"Objective:\n{safe_objective}\n\nBusiness Context:\n{safe_context}\n\nProvide a concise actionable execution plan with governance checks.",
                            temperature=agent_def.temperature if agent_def else 0.2,
                            max_tokens=512,
                            task_id=task.id,
                            agent_instance_id=agent_inst.id if agent_inst else None,
                            department_code=code,
                        )
                        analysis_text = llm_res.content
                        s["total_tokens"] = s.get("total_tokens", 0) + llm_res.total_tokens
                        s["estimated_cost_usd"] = round(
                            s.get("estimated_cost_usd", 0.0) + llm_res.estimated_cost_usd, 6
                        )
                    except ProviderNotConfiguredException:
                        mode_used = "structural_no_llm_key"
                    except Exception as exc:
                        mode_used = "structural_llm_error"
                        analysis_text = f"LLM call failed ({exc}); fell back to structural plan."
                else:
                    mode_used = "structural_no_llm_key"

                if not analysis_text:
                    analysis_text = (
                        f"[Structural Orchestration — No LLM API key configured] "
                        f"{sup_name} reviewed '{task.title}' with {len(s.get('memory_matches', []))} memory chunk(s). "
                        f"Configure OPENAI_API_KEY, ANTHROPIC_API_KEY, or OLLAMA_BASE_URL for live LLM reasoning."
                    )
                    s["llm_mode"] = mode_used

                # Invoke an appropriate Tier 2 internal reversible tool through the Central Tool Gateway
                gw_tool = "create_internal_note"
                gw_params: Dict[str, Any] = {
                    "title": f"{code} Plan: {task.title}",
                    "content": analysis_text[:600],
                }
                if code == "FINANCE" and ("revenue" in (task.input_parameters or {})):
                    gw_tool = "calculate_financial_metrics"
                    gw_params = {
                        "revenue": float(task.input_parameters.get("revenue", 0)),
                        "cost": float(task.input_parameters.get("cost", 0)),
                    }
                elif code == "MARKETING":
                    gw_tool = "draft_campaign_brief"
                    gw_params = {"campaign_name": task.title, "objective": task.description[:300]}
                elif code == "SALES":
                    gw_tool = "draft_sales_proposal"
                    gw_params = {"account_name": str((task.input_parameters or {}).get("account_name", "Target Account")), "scope": task.description[:300]}
                elif code == "TECHNOLOGY":
                    gw_tool = "generate_technical_spec"
                    gw_params = {"component": task.title, "requirements": task.description[:300]}

                gw_result = await ToolGateway.execute(
                    db,
                    tenant=tenant,
                    tool_name=gw_tool,
                    params=gw_params,
                    actor_name=sup_name,
                    actor_user_id=user_id,
                    agent_instance_id=agent_inst.id if agent_inst else None,
                    allowed_tools_acl=agent_def.tools_allowed if agent_def else None,
                    task_id=task.id,
                )

                if agent_inst:
                    agent_inst.last_active_at = datetime.now(timezone.utc)

                outputs.append(
                    {
                        "department_code": code,
                        "supervisor": sup_name,
                        "mode": mode_used,
                        "analysis": analysis_text,
                        "tool_execution": gw_result,
                    }
                )
                db.add(
                    AgentMessage(
                        tenant_id=tenant.id,
                        task_id=task.id,
                        from_agent_name=sup_name,
                        to_agent_name="Master Business Orchestrator",
                        department_code=code,
                        message_type="RESULT",
                        payload={"mode": mode_used, "tool_status": gw_result.get("status")},
                    )
                )
                await _record_step(
                    sup_name,
                    "TOOL_CALL",
                    analysis_text,
                    dept_code=code,
                    tool_call={"tool": gw_tool, "params": gw_params},
                    tool_result=gw_result,
                )

            s["department_outputs"] = outputs
            return s

        async def node_governance_gate(s: OrchestratorState) -> OrchestratorState:
            wf_exec.current_node = "governance_gate"
            tier3 = detect_tier3_action(f"{task.title} {task.description}", task.input_parameters or {})
            if tier3:
                t3_name, t3_params = tier3
                gw_res = await ToolGateway.execute(
                    db,
                    tenant=tenant,
                    tool_name=t3_name,
                    params=t3_params,
                    actor_name="Master Business Orchestrator",
                    actor_user_id=user_id,
                    task_id=task.id,
                )
                ticket_id = gw_res.get("approval_ticket_id")
                if gw_res.get("status") == "PENDING_APPROVAL" and ticket_id:
                    s["pending_ticket_id"] = ticket_id
                    s["status"] = "WAITING_APPROVAL"
                    wf_exec.status = "INTERRUPTED"
                    wf_exec.interrupted_at_node = "governance_gate"
                    await _record_step(
                        "Central Tool Gateway",
                        "APPROVAL_GATE",
                        f"Tier 3 consequential action '{t3_name}' intercepted. Workflow paused awaiting explicit human approval (ticket {ticket_id}).",
                        tool_call={"tool": t3_name, "params": t3_params},
                        tool_result=gw_res,
                        status="WAITING_APPROVAL",
                    )
                    db.add(
                        AgentMessage(
                            tenant_id=tenant.id,
                            task_id=task.id,
                            from_agent_name="Central Tool Gateway",
                            to_agent_name="Human Approver",
                            message_type="APPROVAL_NOTICE",
                            payload={"ticket_id": ticket_id, "action": t3_name},
                        )
                    )
                    await ws_manager.emit_task_event(
                        tenant.id,
                        task.id,
                        "approval_required",
                        {"ticket_id": ticket_id, "action_name": t3_name, "params": t3_params},
                    )
            return s

        async def node_synthesize(s: OrchestratorState) -> OrchestratorState:
            wf_exec.current_node = "synthesize"
            lines = [
                f"# Executive Execution Summary: {task.title}",
                f"- **Departments Engaged:** {', '.join(s.get('routed_departments', []))}",
                f"- **Memory Context Chunks:** {len(s.get('memory_matches', []))}",
                f"- **Execution Mode:** {s.get('llm_mode', 'llm_live')}",
                "",
            ]
            for out in s.get("department_outputs", []):
                lines.append(f"## {out['supervisor']} ({out['department_code']})")
                lines.append(out["analysis"])
                lines.append("")

            summary = "\n".join(lines)
            s["final_summary"] = summary
            s["status"] = "COMPLETED"
            wf_exec.status = "COMPLETED"
            wf_exec.completed_at = datetime.now(timezone.utc)

            db.add(
                TaskArtifact(
                    tenant_id=tenant.id,
                    task_id=task.id,
                    title=f"Execution Report — {task.title}",
                    artifact_type="REPORT",
                    content=summary,
                    metadata_json={
                        "departments": s.get("routed_departments", []),
                        "llm_mode": s.get("llm_mode"),
                        "memory_sources": [m["document_title"] for m in s.get("memory_matches", [])],
                    },
                )
            )
            await _record_step(
                "Master Business Orchestrator",
                "SYNTHESIS",
                f"Synthesized deliverables from {len(s.get('department_outputs', []))} department(s).",
            )
            return s

        # Execute via real LangGraph StateGraph (when installed)
        try:
            from langgraph.graph import StateGraph, END

            graph = StateGraph(OrchestratorState)
            graph.add_node("initialize", node_initialize)
            graph.add_node("retrieve_memory", node_retrieve_memory)
            graph.add_node("route", node_route)
            graph.add_node("supervisors", node_supervisors)
            graph.add_node("governance_gate", node_governance_gate)
            graph.add_node("synthesize", node_synthesize)

            graph.set_entry_point("initialize")
            graph.add_edge("initialize", "retrieve_memory")
            graph.add_edge("retrieve_memory", "route")
            graph.add_edge("route", "supervisors")
            graph.add_edge("supervisors", "governance_gate")
            graph.add_conditional_edges(
                "governance_gate",
                lambda st: "interrupt" if st.get("pending_ticket_id") else "continue",
                {"interrupt": END, "continue": "synthesize"},
            )
            graph.add_edge("synthesize", END)
            compiled = graph.compile()
            final_state = await compiled.ainvoke(state)
            state.update(final_state)
        except ImportError:
            state["execution_engine"] = "state_machine_fallback"
            state = await node_initialize(state)
            state = await node_retrieve_memory(state)
            state = await node_route(state)
            state = await node_supervisors(state)
            state = await node_governance_gate(state)
            if not state.get("pending_ticket_id"):
                state = await node_synthesize(state)

        # Persist final task & workflow checkpoint state
        duration_ms = int((time.time() - start_time) * 1000)
        wf_exec.checkpoint_state = dict(state)
        task.status = state.get("status", "COMPLETED")
        task.total_tokens = state.get("total_tokens", 0)
        task.estimated_cost_usd = state.get("estimated_cost_usd", 0.0)
        task.duration_ms = duration_ms
        task.output_result = {
            "routed_departments": state.get("routed_departments", []),
            "pending_approval_ticket_id": state.get("pending_ticket_id"),
            "execution_engine": state.get("execution_engine"),
            "llm_mode": state.get("llm_mode"),
            "summary": state.get("final_summary") or "Paused awaiting human approval.",
            "department_outputs": state.get("department_outputs", []),
            "memory_sources": [m["document_title"] for m in state.get("memory_matches", [])],
        }
        if task.status == "COMPLETED":
            task.completed_at = datetime.now(timezone.utc)

        await QuotaService.record_usage(db, tenant.id, tasks=1)
        await AuditService.log(
            db,
            tenant_id=tenant.id,
            user_id=user_id,
            actor_type="SYSTEM",
            actor_name="MasterOrchestrator",
            action=f"TASK_{task.status}",
            target_entity="Task",
            target_id=task.id,
            diff_payload={"status": task.status, "departments": state.get("routed_departments", []), "llm_mode": state.get("llm_mode")},
        )
        await db.commit()
        await db.refresh(task)

        if task.status == "COMPLETED":
            await ws_manager.emit_task_event(
                tenant.id,
                task.id,
                "task_completed",
                {"status": task.status, "duration_ms": duration_ms},
            )
        return task

    @staticmethod
    async def resume_after_approval(
        db: AsyncSession,
        *,
        tenant_id: str,
        ticket: ApprovalTicket,
        decision: str,
        reason: str,
        tool_execution_status: Optional[str] = None,
    ) -> None:
        if not ticket.task_id:
            return
        t_res = await db.execute(select(Task).where(Task.id == ticket.task_id, Task.tenant_id == tenant_id))
        task = t_res.scalars().first()
        if not task:
            return

        wf_res = await db.execute(
            select(WorkflowExecution).where(
                WorkflowExecution.task_id == task.id,
                WorkflowExecution.tenant_id == tenant_id,
            )
        )
        wf = wf_res.scalars().first()

        # Update the paused APPROVAL_GATE step status to reflect human decision
        gate_res = await db.execute(
            select(TaskStep).where(
                TaskStep.task_id == task.id,
                TaskStep.tenant_id == tenant_id,
                TaskStep.step_type == "APPROVAL_GATE",
                TaskStep.status == "WAITING_APPROVAL",
            )
        )
        for gate_step in gate_res.scalars().all():
            gate_step.status = decision

        step_num = 99
        if wf and wf.checkpoint_state:
            step_num = int(wf.checkpoint_state.get("step_counter", 1)) + 1

        if decision == "APPROVED":
            final_status = "COMPLETED"
            msg = (
                f"Human approved Tier 3 action '{ticket.action_name}' (reason: {reason or 'Approved'}). "
                f"Tool Gateway execution status: {tool_execution_status or 'RECORDED'}."
            )
        else:
            final_status = "CANCELLED"
            msg = f"Human rejected Tier 3 action '{ticket.action_name}' (reason: {reason or 'Rejected'}). Action cancelled."

        db.add(
            TaskStep(
                tenant_id=tenant_id,
                task_id=task.id,
                agent_name="Master Business Orchestrator",
                step_number=step_num,
                step_type="SYNTHESIS",
                thought_process=msg,
                status="COMPLETED",
            )
        )
        db.add(
            AgentMessage(
                tenant_id=tenant_id,
                task_id=task.id,
                from_agent_name="Human Approver",
                to_agent_name="Master Business Orchestrator",
                message_type="APPROVAL_NOTICE",
                payload={"ticket_id": ticket.id, "decision": decision, "reason": reason},
            )
        )
        task.status = final_status
        task.completed_at = datetime.now(timezone.utc)
        out = dict(task.output_result or {})
        out["approval_decision"] = decision
        out["approval_reason"] = reason
        out["tool_execution_status"] = tool_execution_status
        out["summary"] = (out.get("summary") or "") + f"\n\n---\n**Approval Resolution:** {msg}"
        task.output_result = out

        if wf:
            wf.status = "COMPLETED" if decision == "APPROVED" else "CANCELLED"
            wf.current_node = "completed_after_approval"
            wf.completed_at = datetime.now(timezone.utc)

        await db.flush()
        await ws_manager.emit_task_event(
            tenant_id,
            task.id,
            "task_completed",
            {"status": final_status, "decision": decision, "ticket_id": ticket.id},
        )
