from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.models.tenant import Tenant
from app.models.user import User
from app.schemas.tenant import TenantResponse
from app.schemas.common import APIResponse
from app.api.deps import get_current_tenant, get_current_user

router = APIRouter(prefix="/tenants", tags=["Tenant Management"])


@router.get(
    "/current",
    response_model=APIResponse[TenantResponse],
    summary="Get Details of the Currently Active Tenant Context",
)
async def get_current_tenant_details(
    tenant: Tenant = Depends(get_current_tenant),
):
    return APIResponse(data=TenantResponse.model_validate(tenant))
