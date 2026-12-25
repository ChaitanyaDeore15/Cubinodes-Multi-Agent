from typing import Any, Dict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.agent import AgentInstance
from app.models.approval import ApprovalTicket
from app.models.department import Department
from app.models.memory import MemoryDocument, MemoryChunk
from app.models.monitoring import AgentEvaluation, LLMUsageLog
from app.models.task import Task
from app.models.tenant import Tenant
from app.models.tool import ToolExecution
from app.services.quota_service import QuotaService, TIER_LIMITS, get_tier_limits


class AnalyticsService:
    @staticmethod
    async def get_dashboard_overview(db: AsyncSession, tenant: Tenant) -> Dict[str, Any]:
        tid = tenant.id

        # Tasks by status
        t_res = await db.execute(
            select(Task.status, func.count(Task.id)).where(Task.tenant_id == tid).group_by(Task.status)
        )
        tasks_by_status = {row[0]: int(row[1]) for row in t_res.all()}
        total_tasks = sum(tasks_by_status.values())

        # Approvals by status
        a_res = await db.execute(
            select(ApprovalTicket.status, func.count(ApprovalTicket.id))
            .where(ApprovalTicket.tenant_id == tid)
            .group_by(ApprovalTicket.status)
        )
        approvals_by_status = {row[0]: int(row[1]) for row in a_res.all()}

        # Tool executions by tier
        te_res = await db.execute(
            select(ToolExecution.execution_tier, func.count(ToolExecution.id))
            .where(ToolExecution.tenant_id == tid)
            .group_by(ToolExecution.execution_tier)
        )
        tools_by_tier = {row[0]: int(row[1]) for row in te_res.all()}

        # Average task duration
        avg_dur = (
            await db.execute(select(func.avg(Task.duration_ms)).where(Task.tenant_id == tid))
        ).scalar() or 0.0

        # Agents & Departments & Memory counts
        dept_count = (await db.execute(select(func.count(Department.id)).where(Department.tenant_id == tid))).scalar() or 0
        agent_count = (await db.execute(select(func.count(AgentInstance.id)).where(AgentInstance.tenant_id == tid))).scalar() or 0
        doc_count = (await db.execute(select(func.count(MemoryDocument.id)).where(MemoryDocument.tenant_id == tid))).scalar() or 0
        chunk_count = (await db.execute(select(func.count(MemoryChunk.id)).where(MemoryChunk.tenant_id == tid))).scalar() or 0

        # LLM usage per department
        llm_res = await db.execute(
            select(
                LLMUsageLog.department_code,
                func.sum(LLMUsageLog.total_tokens),
                func.sum(LLMUsageLog.estimated_cost_usd),
                func.avg(LLMUsageLog.latency_ms),
                func.count(LLMUsageLog.id),
            )
            .where(LLMUsageLog.tenant_id == tid)
            .group_by(LLMUsageLog.department_code)
        )
        usage_by_dept = [
            {
                "department": row[0] or "ORCHESTRATOR",
                "tokens": int(row[1] or 0),
                "cost_usd": round(float(row[2] or 0.0), 6),
                "avg_latency_ms": round(float(row[3] or 0.0), 1),
                "calls": int(row[4] or 0),
            }
            for row in llm_res.all()
        ]

        # Evaluation pass rate
        ev_res = await db.execute(
            select(func.count(AgentEvaluation.id), func.avg(AgentEvaluation.overall_score))
            .where(AgentEvaluation.tenant_id == tid)
        )
        ev_row = ev_res.first()
        ev_total = int(ev_row[0] or 0) if ev_row else 0
        ev_avg = round(float(ev_row[1] or 0.0) * 100, 1) if ev_row else 0.0

        # Subscription & quota usage
        usage = await QuotaService.get_or_create_usage(db, tid)
        limits = get_tier_limits(tenant.tier)

        return {
            "summary": {
                "total_tasks": total_tasks,
                "completed_tasks": tasks_by_status.get("COMPLETED", 0),
                "waiting_approval_tasks": tasks_by_status.get("WAITING_APPROVAL", 0),
                "pending_approvals": approvals_by_status.get("PENDING", 0),
                "departments_active": int(dept_count),
                "agents_deployed": int(agent_count),
                "documents_indexed": int(doc_count),
                "memory_chunks": int(chunk_count),
                "avg_task_duration_ms": round(float(avg_dur), 1),
                "eval_count": ev_total,
                "eval_avg_score_pct": ev_avg,
            },
            "tasks_by_status": [{"name": k, "value": v} for k, v in tasks_by_status.items()],
            "approvals_by_status": [{"name": k, "value": v} for k, v in approvals_by_status.items()],
            "tools_by_tier": [{"name": k, "value": v} for k, v in tools_by_tier.items()],
            "usage_by_department": usage_by_dept,
            "subscription": {
                "tier": tenant.tier,
                "limits": limits,
                "available_tiers": TIER_LIMITS,
                "period": usage.period,
                "usage": {
                    "tasks_count": usage.tasks_count,
                    "tokens_used": usage.tokens_used,
                    "tool_executions_count": usage.tool_executions_count,
                    "documents_count": usage.documents_count,
                    "storage_bytes": usage.storage_bytes,
                    "estimated_cost_usd": usage.estimated_cost_usd,
                },
            },
        }
