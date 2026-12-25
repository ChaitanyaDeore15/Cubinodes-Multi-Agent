from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.security import create_access_token, create_refresh_token, decode_token, ROLE_PERMISSIONS
from app.core.exceptions import InvalidCredentialsException
from app.models.user import User
from app.models.tenant import Tenant
from app.schemas.auth import (
    RegisterTenantRequest,
    LoginRequest,
    RefreshTokenRequest,
    TokenResponse,
)
from app.schemas.user import UserResponse
from app.schemas.tenant import TenantResponse
from app.schemas.common import APIResponse
from app.services.auth_service import AuthService
from app.services.tenant_service import TenantService
from app.api.deps import get_current_user_and_tenant

router = APIRouter(prefix="/auth", tags=["Authentication & Access"])


@router.post(
    "/register",
    response_model=APIResponse[TokenResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Register New Organization Tenant and Admin User",
)
async def register_tenant(
    payload: RegisterTenantRequest,
    db: AsyncSession = Depends(get_db),
):
    admin_user, tenant = await AuthService.register_tenant_and_admin(db, payload)
    access_token = create_access_token(subject=admin_user.id, tenant_id=tenant.id, role=admin_user.role)
    refresh_token = create_refresh_token(subject=admin_user.id, tenant_id=tenant.id, role=admin_user.role)
    return APIResponse(
        data=TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            user=UserResponse.model_validate(admin_user),
            tenant=TenantResponse.model_validate(tenant),
        )
    )


@router.post(
    "/login",
    response_model=APIResponse[TokenResponse],
    summary="Authenticate User and Obtain JWT Tokens",
)
async def login(
    payload: LoginRequest,
    db: AsyncSession = Depends(get_db),
):
    user, tenant = await AuthService.authenticate_user(db, payload)
    access_token = create_access_token(subject=user.id, tenant_id=tenant.id, role=user.role)
    refresh_token = create_refresh_token(subject=user.id, tenant_id=tenant.id, role=user.role)
    return APIResponse(
        data=TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            user=UserResponse.model_validate(user),
            tenant=TenantResponse.model_validate(tenant),
        )
    )


@router.get(
    "/me",
    response_model=APIResponse[dict],
    summary="Get Authenticated User Profile, Permissions & Active Tenant Context",
)
async def get_me(
    current_context: tuple[User, Tenant] = Depends(get_current_user_and_tenant),
):
    user, tenant = current_context
    return APIResponse(
        data={
            "user": UserResponse.model_validate(user),
            "tenant": TenantResponse.model_validate(tenant),
            "permissions": sorted(ROLE_PERMISSIONS.get(user.role, set())),
        }
    )


@router.post(
    "/refresh",
    response_model=APIResponse[dict],
    summary="Exchange Refresh Token for New Access Token",
)
async def refresh_token(
    payload: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db),
):
    try:
        decoded = decode_token(payload.refresh_token)
        if decoded.get("type") != "refresh":
            raise InvalidCredentialsException("Invalid token type")
        user_id = decoded.get("sub")
        tenant_id = decoded.get("tenant_id")
    except Exception:
        raise InvalidCredentialsException("Invalid or expired refresh token")

    tenant = await TenantService.get_by_id(db, tenant_id)
    if not tenant or not tenant.is_active:
        raise InvalidCredentialsException("Tenant inactive or not found")

    # Reload authoritative user role from DB rather than trusting stale token claims
    u_res = await db.execute(select(User).where(User.id == user_id, User.tenant_id == tenant_id))
    user = u_res.scalars().first()
    if not user or not user.is_active:
        raise InvalidCredentialsException("User inactive or not found")

    new_access_token = create_access_token(subject=user.id, tenant_id=tenant.id, role=user.role)
    return APIResponse(data={"access_token": new_access_token, "token_type": "bearer"})
