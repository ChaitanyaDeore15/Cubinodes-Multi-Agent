from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.exceptions import EntityNotFoundException
from app.models.task import AgentMessage, Task, TaskArtifact, TaskStep
from app.models.tenant import Tenant
from app.models.user import User
from app.models.workflow import WorkflowDefinition, WorkflowExecution
from app.schemas.common import APIResponse
from app.ai.orchestrator import MasterOrchestrator
from app.api.deps import get_current_tenant, require_permission

router = APIRouter(prefix="/tasks", tags=["Task Execution & Workflow Orchestration"])


class TaskCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    description: str = Field(..., min_length=5)
    department_id: Optional[str] = None
    priority: str = "MEDIUM"
    input_parameters: Dict[str, Any] = Field(default_factory=dict)


class WorkflowCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    description: Optional[str] = None
    department_code: Optional[str] = None
    graph_config: Dict[str, Any] = Field(default_factory=dict)


def _serialize_task(t: Task) -> Dict[str, Any]:
    return {
        "id": t.id,
        "tenant_id": t.tenant_id,
        "submitted_by_user_id": t.submitted_by_user_id,
        "department_id": t.department_id,
        "assigned_agent_id": t.assigned_agent_id,
        "title": t.title,
        "description": t.description,
        "status": t.status,
        "priority": t.priority,
        "input_parameters": t.input_parameters,
        "output_result": t.output_result,
        "error_message": t.error_message,
        "total_tokens": t.total_tokens,
        "estimated_cost_usd": t.estimated_cost_usd,
        "duration_ms": t.duration_ms,
        "created_at": t.created_at,
        "completed_at": t.completed_at,
    }


@router.get("", response_model=APIResponse[List[Dict[str, Any]]])
async def list_tasks(
    status_filter: Optional[str] = None,
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Task).where(Task.tenant_id == tenant.id)
    if status_filter:
        stmt = stmt.where(Task.status == status_filter.upper())
    stmt = stmt.order_by(Task.created_at.desc())
    res = await db.execute(stmt)
    return APIResponse(data=[_serialize_task(t) for t in res.scalars().all()])


@router.post("", response_model=APIResponse[Dict[str, Any]], status_code=status.HTTP_201_CREATED)
async def submit_task(
    payload: TaskCreateRequest,
    ctx: tuple[User, Tenant] = Depends(require_permission("submit:tasks")),
    db: AsyncSession = Depends(get_db),
):
    user, tenant = ctx
    task = Task(
        tenant_id=tenant.id,
        submitted_by_user_id=user.id,
        department_id=payload.department_id,
        title=payload.title,
        description=payload.description,
        priority=payload.priority.upper(),
        status="QUEUED",
        input_parameters=payload.input_parameters,
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)

    executed = await MasterOrchestrator.run_task(
        db,
        tenant=tenant,
        task=task,
        user_id=user.id,
        actor_name=user.full_name,
    )
    return APIResponse(data=_serialize_task(executed))


@router.get("/workflows/definitions", response_model=APIResponse[List[Dict[str, Any]]])
async def list_workflows(
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(WorkflowDefinition)
        .where(WorkflowDefinition.tenant_id == tenant.id)
        .order_by(WorkflowDefinition.created_at.desc())
    )
    items = [
        {
            "id": w.id,
            "name": w.name,
            "description": w.description,
            "department_code": w.department_code,
            "graph_config": w.graph_config,
            "version": w.version,
            "is_active": w.is_active,
        }
        for w in res.scalars().all()
    ]
    return APIResponse(data=items)


@router.post("/workflows/definitions", response_model=APIResponse[Dict[str, Any]], status_code=status.HTTP_201_CREATED)
async def create_workflow(
    payload: WorkflowCreateRequest,
    ctx: tuple[User, Tenant] = Depends(require_permission("manage:agents")),
    db: AsyncSession = Depends(get_db),
):
    _, tenant = ctx
    wf = WorkflowDefinition(
        tenant_id=tenant.id,
        name=payload.name,
        description=payload.description,
        department_code=payload.department_code,
        graph_config=payload.graph_config,
    )
    db.add(wf)
    await db.commit()
    await db.refresh(wf)
    return APIResponse(data={"id": wf.id, "name": wf.name, "version": wf.version, "graph_config": wf.graph_config})


@router.get("/workflows/executions", response_model=APIResponse[List[Dict[str, Any]]])
async def list_workflow_executions(
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(WorkflowExecution)
        .where(WorkflowExecution.tenant_id == tenant.id)
        .order_by(WorkflowExecution.created_at.desc())
        .limit(50)
    )
    items = [
        {
            "id": e.id,
            "task_id": e.task_id,
            "engine_type": e.engine_type,
            "status": e.status,
            "current_node": e.current_node,
            "interrupted_at_node": e.interrupted_at_node,
            "started_at": e.started_at,
            "completed_at": e.completed_at,
        }
        for e in res.scalars().all()
    ]
    return APIResponse(data=items)


@router.get("/{task_id}", response_model=APIResponse[Dict[str, Any]])
async def get_task_detail(
    task_id: str,
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Task).where(Task.id == task_id, Task.tenant_id == tenant.id))
    task = res.scalars().first()
    if not task:
        raise EntityNotFoundException("Task", task_id)

    steps_res = await db.execute(
        select(TaskStep)
        .where(TaskStep.task_id == task.id, TaskStep.tenant_id == tenant.id)
        .order_by(TaskStep.step_number.asc())
    )
    art_res = await db.execute(
        select(TaskArtifact).where(TaskArtifact.task_id == task.id, TaskArtifact.tenant_id == tenant.id)
    )
    msg_res = await db.execute(
        select(AgentMessage)
        .where(AgentMessage.task_id == task.id, AgentMessage.tenant_id == tenant.id)
        .order_by(AgentMessage.created_at.asc())
    )

    data = _serialize_task(task)
    data["steps"] = [
        {
            "id": s.id,
            "step_number": s.step_number,
            "agent_name": s.agent_name,
            "department_code": s.department_code,
            "step_type": s.step_type,
            "thought_process": s.thought_process,
            "tool_call": s.tool_call,
            "tool_result": s.tool_result,
            "status": s.status,
            "created_at": s.created_at,
        }
        for s in steps_res.scalars().all()
    ]
    data["artifacts"] = [
        {
            "id": a.id,
            "title": a.title,
            "artifact_type": a.artifact_type,
            "content": a.content,
            "metadata_json": a.metadata_json,
            "created_at": a.created_at,
        }
        for a in art_res.scalars().all()
    ]
    data["messages"] = [
        {
            "id": m.id,
            "from_agent_name": m.from_agent_name,
            "to_agent_name": m.to_agent_name,
            "department_code": m.department_code,
            "message_type": m.message_type,
            "payload": m.payload,
            "created_at": m.created_at,
        }
        for m in msg_res.scalars().all()
    ]
    return APIResponse(data=data)
