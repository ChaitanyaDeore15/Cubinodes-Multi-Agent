from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.models.department import Department
from app.models.tenant import Tenant
from app.schemas.department import DepartmentResponse
from app.schemas.common import APIResponse
from app.api.deps import get_current_tenant

router = APIRouter(prefix="/departments", tags=["Department Operations"])


@router.get(
    "",
    response_model=APIResponse[List[DepartmentResponse]],
    summary="List All Departments for Current Tenant",
)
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
    depts = result.scalars().all()
    
    return APIResponse(
        data=[DepartmentResponse.model_validate(d) for d in depts]
    )
