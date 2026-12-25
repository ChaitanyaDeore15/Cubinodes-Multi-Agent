from typing import Any, Dict, List
from pydantic import BaseModel, EmailStr, Field
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.exceptions import AIBOSException
from app.core.security import get_password_hash
from app.models.tenant import Tenant
from app.models.user import User, UserRole
from app.schemas.tenant import TenantResponse
from app.schemas.user import UserResponse
from app.schemas.common import APIResponse
from app.services.audit_service import AuditService
from app.services.quota_service import TIER_LIMITS
from app.api.deps import get_current_tenant, require_permission

router = APIRouter(prefix="/tenants", tags=["Tenant Management"])


class TenantSettingsUpdate(BaseModel):
    name: str | None = None
    settings: Dict[str, Any] = Field(default_factory=dict)


class TenantTierUpdate(BaseModel):
    tier: str


class CreateMemberRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=255)
    password: str = Field(..., min_length=8)
    role: str = "AGENT_OPERATOR"


@router.get("/current", response_model=APIResponse[TenantResponse])
async def get_current_tenant_details(tenant: Tenant = Depends(get_current_tenant)):
    return APIResponse(data=TenantResponse.model_validate(tenant))


@router.patch("/current/settings", response_model=APIResponse[TenantResponse])
async def update_tenant_settings(
    payload: TenantSettingsUpdate,
    ctx: tuple[User, Tenant] = Depends(require_permission("manage:tenant")),
    db: AsyncSession = Depends(get_db),
):
    user, tenant = ctx
    if payload.name:
        tenant.name = payload.name
    tenant.settings = {**(tenant.settings or {}), **payload.settings}
    await AuditService.log(
        db,
        tenant_id=tenant.id,
        user_id=user.id,
        actor_name=user.full_name,
        action="TENANT_SETTINGS_UPDATED",
        target_entity="Tenant",
        target_id=tenant.id,
        diff_payload={"name": payload.name, "settings_keys": list(payload.settings.keys())},
    )
    await db.commit()
    await db.refresh(tenant)
    return APIResponse(data=TenantResponse.model_validate(tenant))


@router.patch("/current/tier", response_model=APIResponse[TenantResponse])
async def update_tenant_tier(
    payload: TenantTierUpdate,
    ctx: tuple[User, Tenant] = Depends(require_permission("manage:tenant")),
    db: AsyncSession = Depends(get_db),
):
    user, tenant = ctx
    tier = payload.tier.upper()
    if tier not in TIER_LIMITS:
        raise AIBOSException(status_code=422, code="INVALID_TIER", message=f"Tier must be one of: {', '.join(TIER_LIMITS.keys())}")
    old_tier = tenant.tier
    tenant.tier = tier
    await AuditService.log(
        db,
        tenant_id=tenant.id,
        user_id=user.id,
        actor_name=user.full_name,
        action="SUBSCRIPTION_TIER_CHANGED",
        target_entity="Tenant",
        target_id=tenant.id,
        diff_payload={"from_tier": old_tier, "to_tier": tier},
    )
    await db.commit()
    await db.refresh(tenant)
    return APIResponse(data=TenantResponse.model_validate(tenant))


@router.get("/current/users", response_model=APIResponse[List[UserResponse]])
async def list_tenant_users(
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(User).where(User.tenant_id == tenant.id).order_by(User.created_at.asc()))
    return APIResponse(data=[UserResponse.model_validate(u) for u in res.scalars().all()])


@router.post("/current/users", response_model=APIResponse[UserResponse], status_code=status.HTTP_201_CREATED)
async def create_tenant_user(
    payload: CreateMemberRequest,
    ctx: tuple[User, Tenant] = Depends(require_permission("manage:users")),
    db: AsyncSession = Depends(get_db),
):
    admin, tenant = ctx
    valid_roles = {r.value for r in UserRole}
    role = payload.role.upper()
    if role not in valid_roles:
        raise AIBOSException(status_code=422, code="INVALID_ROLE", message=f"Role must be one of: {', '.join(sorted(valid_roles))}")

    existing = await db.execute(
        select(User).where(User.tenant_id == tenant.id, User.email == payload.email.lower().strip())
    )
    if existing.scalars().first():
        raise AIBOSException(status_code=400, code="EMAIL_EXISTS", message="A user with this email already exists in this tenant.")

    member = User(
        tenant_id=tenant.id,
        email=payload.email.lower().strip(),
        hashed_password=get_password_hash(payload.password),
        full_name=payload.full_name,
        role=role,
        is_active=True,
    )
    db.add(member)
    await db.flush()
    await AuditService.log(
        db,
        tenant_id=tenant.id,
        user_id=admin.id,
        actor_name=admin.full_name,
        action="USER_CREATED",
        target_entity="User",
        target_id=member.id,
        diff_payload={"email": member.email, "role": role},
    )
    await db.commit()
    await db.refresh(member)
    return APIResponse(data=UserResponse.model_validate(member))
