from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.models.tenant import Tenant
from app.models.tool import IntegrationConnection, ToolDefinition, ToolExecution
from app.models.user import User
from app.schemas.common import APIResponse
from app.ai.gateway.gateway import ToolGateway
from app.ai.gateway.registry import seed_default_tools
from app.services.integration_service import IntegrationService
from app.api.deps import get_current_tenant, require_permission

router = APIRouter(prefix="/tools", tags=["Tool Gateway & Integrations"])


class ToolExecuteRequest(BaseModel):
    tool_name: str
    params: Dict[str, Any] = Field(default_factory=dict)
    idempotency_key: Optional[str] = None
    task_id: Optional[str] = None


class IntegrationUpdateRequest(BaseModel):
    config_public: Dict[str, Any] = Field(default_factory=dict)
    secret_credentials: Optional[Dict[str, str]] = None


@router.get("", response_model=APIResponse[List[Dict[str, Any]]])
async def list_tools(
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    await seed_default_tools(db, tenant.id)
    await db.commit()
    res = await db.execute(
        select(ToolDefinition)
        .where(ToolDefinition.tenant_id == tenant.id)
        .order_by(ToolDefinition.tier.asc(), ToolDefinition.name.asc())
    )
    items = [
        {
            "id": t.id,
            "name": t.name,
            "display_name": t.display_name,
            "description": t.description,
            "tier": t.tier,
            "department_code": t.department_code,
            "adapter_type": t.adapter_type,
            "integration_provider": t.integration_provider,
            "input_schema": t.input_schema,
            "requires_roles": t.requires_roles,
            "is_enabled": t.is_enabled,
        }
        for t in res.scalars().all()
    ]
    return APIResponse(data=items)


@router.post("/execute", response_model=APIResponse[Dict[str, Any]])
async def execute_tool(
    payload: ToolExecuteRequest,
    ctx: tuple[User, Tenant] = Depends(require_permission("submit:tasks")),
    db: AsyncSession = Depends(get_db),
):
    user, tenant = ctx
    result = await ToolGateway.execute(
        db,
        tenant=tenant,
        tool_name=payload.tool_name,
        params=payload.params,
        actor_name=user.full_name,
        actor_user_id=user.id,
        actor_role=user.role,
        task_id=payload.task_id,
        idempotency_key=payload.idempotency_key,
    )
    return APIResponse(data=result)


@router.get("/executions", response_model=APIResponse[List[Dict[str, Any]]])
async def list_tool_executions(
    limit: int = 50,
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(ToolExecution)
        .where(ToolExecution.tenant_id == tenant.id)
        .order_by(ToolExecution.created_at.desc())
        .limit(limit)
    )
    items = [
        {
            "id": e.id,
            "task_id": e.task_id,
            "tool_name": e.tool_name,
            "idempotency_key": e.idempotency_key,
            "execution_tier": e.execution_tier,
            "request_params": e.request_params,
            "response_payload": e.response_payload,
            "status": e.status,
            "error_message": e.error_message,
            "execution_duration_ms": e.execution_duration_ms,
            "approval_ticket_id": e.approval_ticket_id,
            "requested_by_actor": e.requested_by_actor,
            "created_at": e.created_at,
        }
        for e in res.scalars().all()
    ]
    return APIResponse(data=items)


@router.get("/integrations", response_model=APIResponse[List[Dict[str, Any]]])
async def list_integrations(
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    await IntegrationService.seed_default_integrations(db, tenant.id)
    await db.commit()
    res = await db.execute(
        select(IntegrationConnection)
        .where(IntegrationConnection.tenant_id == tenant.id)
        .order_by(IntegrationConnection.category.asc(), IntegrationConnection.display_name.asc())
    )
    # NEVER expose encrypted_credentials in API responses!
    items = [
        {
            "id": c.id,
            "provider": c.provider,
            "display_name": c.display_name,
            "category": c.category,
            "status": c.status,
            "config_public": c.config_public,
            "has_credentials": bool(c.encrypted_credentials),
            "last_error": c.last_error,
            "last_verified_at": c.last_verified_at,
        }
        for c in res.scalars().all()
    ]
    return APIResponse(data=items)


@router.put("/integrations/{provider}", response_model=APIResponse[Dict[str, Any]])
async def configure_integration(
    provider: str,
    payload: IntegrationUpdateRequest,
    ctx: tuple[User, Tenant] = Depends(require_permission("manage:integrations")),
    db: AsyncSession = Depends(get_db),
):
    user, tenant = ctx
    conn = await IntegrationService.configure_integration(
        db,
        tenant_id=tenant.id,
        user_id=user.id,
        provider=provider.lower(),
        config_public=payload.config_public,
        secret_credentials=payload.secret_credentials,
    )
    return APIResponse(
        data={
            "id": conn.id,
            "provider": conn.provider,
            "display_name": conn.display_name,
            "category": conn.category,
            "status": conn.status,
            "config_public": conn.config_public,
            "has_credentials": bool(conn.encrypted_credentials),
        }
    )
