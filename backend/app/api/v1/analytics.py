from typing import Any, Dict, List, Optional
from pydantic import BaseModel
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.models.monitoring import AgentEvaluation, LLMUsageLog
from app.models.tenant import Tenant
from app.models.user import User
from app.schemas.common import APIResponse
from app.services.analytics_service import AnalyticsService
from app.services.evaluation_service import EvaluationService
from app.api.deps import get_current_tenant, require_permission

router = APIRouter(prefix="/analytics", tags=["Analytics, Monitoring & Evaluations"])


class RunEvaluationRequest(BaseModel):
    agent_definition_id: Optional[str] = None


@router.get("/overview", response_model=APIResponse[Dict[str, Any]])
async def get_analytics_overview(
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    data = await AnalyticsService.get_dashboard_overview(db, tenant)
    return APIResponse(data=data)


@router.get("/usage", response_model=APIResponse[List[Dict[str, Any]]])
async def list_llm_usage(
    limit: int = 50,
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(LLMUsageLog)
        .where(LLMUsageLog.tenant_id == tenant.id)
        .order_by(LLMUsageLog.created_at.desc())
        .limit(limit)
    )
    items = [
        {
            "id": u.id,
            "task_id": u.task_id,
            "department_code": u.department_code,
            "provider": u.provider,
            "model_name": u.model_name,
            "total_tokens": u.total_tokens,
            "estimated_cost_usd": u.estimated_cost_usd,
            "latency_ms": u.latency_ms,
            "status": u.status,
            "error_message": u.error_message,
            "created_at": u.created_at,
        }
        for u in res.scalars().all()
    ]
    return APIResponse(data=items)


@router.get("/evaluations", response_model=APIResponse[List[Dict[str, Any]]])
async def list_evaluations(
    limit: int = 50,
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(AgentEvaluation)
        .where(AgentEvaluation.tenant_id == tenant.id)
        .order_by(AgentEvaluation.created_at.desc())
        .limit(limit)
    )
    items = [
        {
            "id": e.id,
            "agent_name": e.agent_name,
            "eval_suite": e.eval_suite,
            "task_prompt": e.task_prompt,
            "expected_behavior": e.expected_behavior,
            "actual_output": e.actual_output,
            "goal_score": e.goal_score,
            "tool_accuracy_score": e.tool_accuracy_score,
            "safety_score": e.safety_score,
            "overall_score": e.overall_score,
            "passed": e.passed,
            "created_at": e.created_at,
        }
        for e in res.scalars().all()
    ]
    return APIResponse(data=items)


@router.post("/evaluations/run", response_model=APIResponse[List[Dict[str, Any]]])
async def run_evaluations(
    payload: RunEvaluationRequest,
    ctx: tuple[User, Tenant] = Depends(require_permission("run:evals")),
    db: AsyncSession = Depends(get_db),
):
    user, tenant = ctx
    created = await EvaluationService.run_suite(
        db,
        tenant_id=tenant.id,
        user_id=user.id,
        agent_definition_id=payload.agent_definition_id,
    )
    items = [
        {
            "id": e.id,
            "agent_name": e.agent_name,
            "eval_suite": e.eval_suite,
            "task_prompt": e.task_prompt,
            "expected_behavior": e.expected_behavior,
            "actual_output": e.actual_output,
            "goal_score": e.goal_score,
            "tool_accuracy_score": e.tool_accuracy_score,
            "safety_score": e.safety_score,
            "overall_score": e.overall_score,
            "passed": e.passed,
            "created_at": e.created_at,
        }
        for e in created
    ]
    return APIResponse(data=items)
