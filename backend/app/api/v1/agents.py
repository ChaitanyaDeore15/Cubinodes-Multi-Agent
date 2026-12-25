from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.exceptions import EntityNotFoundException
from app.models.agent import AgentDefinition, AgentInstance, AgentVersion
from app.models.tenant import Tenant
from app.models.user import User
from app.schemas.common import APIResponse
from app.services.agent_service import AgentService
from app.ai.llm_provider import LLMProviderRouter
from app.api.deps import get_current_tenant, require_permission

router = APIRouter(prefix="/agents", tags=["Agent Registry & Versioning"])


class AgentCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    role_type: str = "SPECIALIST"  # MASTER, SUPERVISOR, SPECIALIST
    department_code: Optional[str] = None
    description: Optional[str] = None
    system_prompt: str = Field(..., min_length=10)
    model_provider: str = "openai"
    model_name: str = "gpt-4o-mini"
    temperature: float = Field(0.2, ge=0.0, le=2.0)
    max_tokens: int = Field(2048, ge=64, le=32768)
    tools_allowed: List[str] = Field(default_factory=list)
    memory_scopes: List[str] = Field(default_factory=lambda: ["ENTERPRISE", "DEPARTMENT"])
    capabilities: List[str] = Field(default_factory=list)
    change_note: Optional[str] = None


class AgentUpdateRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    system_prompt: Optional[str] = None
    model_provider: Optional[str] = None
    model_name: Optional[str] = None
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0)
    max_tokens: Optional[int] = Field(None, ge=64, le=32768)
    tools_allowed: Optional[List[str]] = None
    memory_scopes: Optional[List[str]] = None
    capabilities: Optional[List[str]] = None
    is_active: Optional[bool] = None
    change_note: Optional[str] = None


def _serialize_def(d: AgentDefinition) -> Dict[str, Any]:
    return {
        "id": d.id,
        "tenant_id": d.tenant_id,
        "name": d.name,
        "role_type": d.role_type,
        "department_code": d.department_code,
        "description": d.description,
        "system_prompt": d.system_prompt,
        "model_provider": d.model_provider,
        "model_name": d.model_name,
        "temperature": d.temperature,
        "max_tokens": d.max_tokens,
        "tools_allowed": d.tools_allowed,
        "memory_scopes": d.memory_scopes,
        "capabilities": d.capabilities,
        "version": d.version,
        "is_active": d.is_active,
        "created_at": d.created_at,
        "updated_at": d.updated_at,
    }


@router.get("", response_model=APIResponse[List[Dict[str, Any]]])
async def list_agents(
    role_type: Optional[str] = None,
    department_code: Optional[str] = None,
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(AgentDefinition).where(AgentDefinition.tenant_id == tenant.id)
    if role_type:
        stmt = stmt.where(AgentDefinition.role_type == role_type.upper())
    if department_code:
        stmt = stmt.where(AgentDefinition.department_code == department_code.upper())
    stmt = stmt.order_by(AgentDefinition.role_type.asc(), AgentDefinition.name.asc())
    res = await db.execute(stmt)
    return APIResponse(data=[_serialize_def(d) for d in res.scalars().all()])


@router.get("/instances", response_model=APIResponse[List[Dict[str, Any]]])
async def list_agent_instances(
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(AgentInstance, AgentDefinition)
        .join(AgentDefinition, AgentInstance.definition_id == AgentDefinition.id)
        .where(AgentInstance.tenant_id == tenant.id)
        .order_by(AgentDefinition.role_type.asc(), AgentInstance.instance_name.asc())
    )
    items = []
    for inst, defn in res.all():
        items.append(
            {
                "id": inst.id,
                "definition_id": defn.id,
                "department_id": inst.department_id,
                "department_code": defn.department_code,
                "instance_name": inst.instance_name,
                "role_type": defn.role_type,
                "status": inst.status,
                "version": defn.version,
                "model_provider": defn.model_provider,
                "model_name": defn.model_name,
                "tools_allowed": defn.tools_allowed,
                "last_active_at": inst.last_active_at,
            }
        )
    return APIResponse(data=items)


@router.get("/providers/status", response_model=APIResponse[Dict[str, Any]])
async def get_llm_providers_status(
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    status_data = await LLMProviderRouter.get_provider_status(db, tenant.id)
    return APIResponse(data=status_data)


@router.post("/seed", response_model=APIResponse[dict])
async def seed_agents(
    ctx: tuple[User, Tenant] = Depends(require_permission("manage:agents")),
    db: AsyncSession = Depends(get_db),
):
    _, tenant = ctx
    created = await AgentService.seed_default_agents(db, tenant.id)
    await db.commit()
    return APIResponse(data={"seeded_count": len(created)})


@router.post("", response_model=APIResponse[Dict[str, Any]], status_code=status.HTTP_201_CREATED)
async def create_agent(
    payload: AgentCreateRequest,
    ctx: tuple[User, Tenant] = Depends(require_permission("manage:agents")),
    db: AsyncSession = Depends(get_db),
):
    user, tenant = ctx
    defn, inst = await AgentService.create_agent(
        db,
        tenant_id=tenant.id,
        user_id=user.id,
        data=payload.model_dump(),
    )
    return APIResponse(data={**_serialize_def(defn), "instance_id": inst.id})


@router.get("/{definition_id}", response_model=APIResponse[Dict[str, Any]])
async def get_agent(
    definition_id: str,
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(AgentDefinition).where(AgentDefinition.id == definition_id, AgentDefinition.tenant_id == tenant.id)
    )
    defn = res.scalars().first()
    if not defn:
        raise EntityNotFoundException("AgentDefinition", definition_id)
    return APIResponse(data=_serialize_def(defn))


@router.patch("/{definition_id}", response_model=APIResponse[Dict[str, Any]])
async def update_agent(
    definition_id: str,
    payload: AgentUpdateRequest,
    ctx: tuple[User, Tenant] = Depends(require_permission("manage:agents")),
    db: AsyncSession = Depends(get_db),
):
    user, tenant = ctx
    defn = await AgentService.update_agent_create_version(
        db,
        tenant_id=tenant.id,
        user_id=user.id,
        definition_id=definition_id,
        updates=payload.model_dump(exclude_unset=True),
    )
    return APIResponse(data=_serialize_def(defn))


@router.get("/{definition_id}/versions", response_model=APIResponse[List[Dict[str, Any]]])
async def list_agent_versions(
    definition_id: str,
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(AgentVersion)
        .where(AgentVersion.tenant_id == tenant.id, AgentVersion.definition_id == definition_id)
        .order_by(AgentVersion.version.desc())
    )
    versions = [
        {
            "id": v.id,
            "definition_id": v.definition_id,
            "version": v.version,
            "system_prompt": v.system_prompt,
            "model_provider": v.model_provider,
            "model_name": v.model_name,
            "temperature": v.temperature,
            "max_tokens": v.max_tokens,
            "tools_allowed": v.tools_allowed,
            "memory_scopes": v.memory_scopes,
            "change_note": v.change_note,
            "created_at": v.created_at,
        }
        for v in res.scalars().all()
    ]
    return APIResponse(data=versions)


@router.post("/{definition_id}/rollback/{target_version}", response_model=APIResponse[Dict[str, Any]])
async def rollback_agent(
    definition_id: str,
    target_version: int,
    ctx: tuple[User, Tenant] = Depends(require_permission("manage:agents")),
    db: AsyncSession = Depends(get_db),
):
    user, tenant = ctx
    defn = await AgentService.rollback_agent_version(
        db,
        tenant_id=tenant.id,
        user_id=user.id,
        definition_id=definition_id,
        target_version=target_version,
    )
    return APIResponse(data=_serialize_def(defn))
