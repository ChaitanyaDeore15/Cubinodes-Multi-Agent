from typing import AsyncGenerator, Optional
from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from jose import JWTError

from app.core.database import get_db
from app.core.security import decode_token
from app.core.tenant_context import set_current_tenant_id, set_current_user_id
from app.core.exceptions import InvalidCredentialsException, TenantAccessDeniedException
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
        user_id = payload.get("sub")
        tenant_id = payload.get("tenant_id")
        if not user_id or not tenant_id:
            raise InvalidCredentialsException("Malformed token claims")
    except JWTError:
        raise InvalidCredentialsException("Invalid or expired token")

    # Look up User
    stmt = select(User).where(User.id == user_id, User.tenant_id == tenant_id)
    result = await db.execute(stmt)
    user = result.scalars().first()
    if not user or not user.is_active:
        raise InvalidCredentialsException("User not found or deactivated")

    # Look up Tenant
    tenant_stmt = select(Tenant).where(Tenant.id == tenant_id)
    t_result = await db.execute(tenant_stmt)
    tenant = t_result.scalars().first()
    if not tenant or not tenant.is_active:
        raise TenantAccessDeniedException("Tenant not found or suspended")

    # Bind to request-scoped ContextVars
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
