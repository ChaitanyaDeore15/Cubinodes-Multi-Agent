from typing import Callable, Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from jose import JWTError

from app.core.database import get_db, apply_rls_tenant_context
from app.core.security import decode_token, has_permission
from app.core.tenant_context import set_current_tenant_id, set_current_user_id
from app.core.exceptions import (
    InvalidCredentialsException,
    PermissionDeniedException,
    TenantAccessDeniedException,
)
from app.models.user import User
from app.models.tenant import Tenant

security_scheme = HTTPBearer(auto_error=False)


async def get_current_user_and_tenant(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: AsyncSession = Depends(get_db),
) -> tuple[User, Tenant]:
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "UNAUTHORIZED", "message": "Missing authentication credentials."},
        )

    token = credentials.credentials
    try:
        payload = decode_token(token)
        if payload.get("type") not in (None, "access"):
            raise InvalidCredentialsException("Invalid token type")
        user_id = payload.get("sub")
        tenant_id = payload.get("tenant_id")
        if not user_id or not tenant_id:
            raise InvalidCredentialsException("Malformed token claims")
    except JWTError:
        raise InvalidCredentialsException("Invalid or expired token")

    # Apply PostgreSQL RLS session context before querying tenant-scoped tables
    await apply_rls_tenant_context(db, str(tenant_id))

    stmt = select(User).where(User.id == user_id, User.tenant_id == tenant_id)
    result = await db.execute(stmt)
    user = result.scalars().first()
    if not user or not user.is_active:
        raise InvalidCredentialsException("User not found or deactivated")

    tenant_stmt = select(Tenant).where(Tenant.id == tenant_id)
    t_result = await db.execute(tenant_stmt)
    tenant = t_result.scalars().first()
    if not tenant or not tenant.is_active:
        raise TenantAccessDeniedException("Tenant not found or suspended")

    set_current_tenant_id(tenant.id)
    set_current_user_id(user.id)
    return user, tenant


async def get_current_user(
    user_and_tenant: tuple[User, Tenant] = Depends(get_current_user_and_tenant),
) -> User:
    return user_and_tenant[0]


async def get_current_tenant(
    user_and_tenant: tuple[User, Tenant] = Depends(get_current_user_and_tenant),
) -> Tenant:
    return user_and_tenant[1]


def require_permission(permission: str) -> Callable:
    async def _checker(
        user_and_tenant: tuple[User, Tenant] = Depends(get_current_user_and_tenant),
    ) -> tuple[User, Tenant]:
        user, tenant = user_and_tenant
        if not has_permission(user.role, permission):
            raise PermissionDeniedException(
                f"Role '{user.role}' lacks required permission '{permission}'."
            )
        return user, tenant

    return _checker
