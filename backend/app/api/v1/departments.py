from typing import List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.exceptions import AIBOSException, EntityNotFoundException
from app.models.department import Department
from app.models.tenant import Tenant
from app.models.user import User
from app.schemas.department import DepartmentCreate, DepartmentResponse
from app.schemas.common import APIResponse
from app.services.audit_service import AuditService
from app.api.deps import get_current_tenant, require_permission

router = APIRouter(prefix="/departments", tags=["Department Operations"])


class DepartmentUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    description: Optional[str] = None
    is_active: Optional[bool] = None
    manager_agent_id: Optional[str] = None


@router.get("", response_model=APIResponse[List[DepartmentResponse]])
async def list_departments(
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(Department)
        .where(Department.tenant_id == tenant.id)
        .order_by(Department.name.asc())
    )
    result = await db.execute(stmt)
    return APIResponse(data=[DepartmentResponse.model_validate(d) for d in result.scalars().all()])


@router.post("", response_model=APIResponse[DepartmentResponse], status_code=status.HTTP_201_CREATED)
async def create_department(
    payload: DepartmentCreate,
    ctx: tuple[User, Tenant] = Depends(require_permission("manage:departments")),
    db: AsyncSession = Depends(get_db),
):
    user, tenant = ctx
    code = payload.code.upper().strip()
    existing = await db.execute(
        select(Department).where(Department.tenant_id == tenant.id, Department.code == code)
    )
    if existing.scalars().first():
        raise AIBOSException(status_code=400, code="DEPARTMENT_EXISTS", message=f"Department code '{code}' already exists.")

    dept = Department(
        tenant_id=tenant.id,
        name=payload.name,
        code=code,
        description=payload.description,
        is_active=payload.is_active,
        manager_agent_id=payload.manager_agent_id,
    )
    db.add(dept)
    await db.flush()
    await AuditService.log(
        db,
        tenant_id=tenant.id,
        user_id=user.id,
        actor_name=user.full_name,
        action="DEPARTMENT_CREATED",
        target_entity="Department",
        target_id=dept.id,
        diff_payload={"code": dept.code, "name": dept.name},
    )
    await db.commit()
    await db.refresh(dept)
    return APIResponse(data=DepartmentResponse.model_validate(dept))


@router.patch("/{dept_id}", response_model=APIResponse[DepartmentResponse])
async def update_department(
    dept_id: str,
    payload: DepartmentUpdate,
    ctx: tuple[User, Tenant] = Depends(require_permission("manage:departments")),
    db: AsyncSession = Depends(get_db),
):
    user, tenant = ctx
    res = await db.execute(select(Department).where(Department.id == dept_id, Department.tenant_id == tenant.id))
    dept = res.scalars().first()
    if not dept:
        raise EntityNotFoundException("Department", dept_id)

    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(dept, k, v)
    await AuditService.log(
        db,
        tenant_id=tenant.id,
        user_id=user.id,
        actor_name=user.full_name,
        action="DEPARTMENT_UPDATED",
        target_entity="Department",
        target_id=dept.id,
        diff_payload=payload.model_dump(exclude_unset=True),
    )
    await db.commit()
    await db.refresh(dept)
    return APIResponse(data=DepartmentResponse.model_validate(dept))


@router.delete("/{dept_id}", response_model=APIResponse[dict])
async def delete_department(
    dept_id: str,
    ctx: tuple[User, Tenant] = Depends(require_permission("manage:departments")),
    db: AsyncSession = Depends(get_db),
):
    user, tenant = ctx
    res = await db.execute(select(Department).where(Department.id == dept_id, Department.tenant_id == tenant.id))
    dept = res.scalars().first()
    if not dept:
        raise EntityNotFoundException("Department", dept_id)

    await db.delete(dept)
    await AuditService.log(
        db,
        tenant_id=tenant.id,
        user_id=user.id,
        actor_name=user.full_name,
        action="DEPARTMENT_DELETED",
        target_entity="Department",
        target_id=dept_id,
        diff_payload={"code": dept.code},
    )
    await db.commit()
    return APIResponse(data={"deleted": True, "id": dept_id})
