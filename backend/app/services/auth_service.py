from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.tenant import Tenant
from app.models.user import User, UserRole
from app.models.audit import AuditLog
from app.schemas.auth import RegisterTenantRequest, LoginRequest
from app.schemas.tenant import TenantCreate
from app.services.tenant_service import TenantService
from app.core.security import verify_password, get_password_hash, create_access_token, create_refresh_token
from app.core.exceptions import InvalidCredentialsException, AIBOSException


class AuthService:
    @staticmethod
    async def register_tenant_and_admin(db: AsyncSession, data: RegisterTenantRequest) -> tuple[User, Tenant]:
        # Check if slug exists
        existing_tenant = await TenantService.get_by_slug(db, data.tenant_slug)
        if existing_tenant:
            raise AIBOSException(
                status_code=400,
                code="SLUG_ALREADY_EXISTS",
                message=f"Tenant slug '{data.tenant_slug}' is already taken.",
            )

        # Create Tenant & initial departments
        tenant_create = TenantCreate(
            name=data.tenant_name,
            slug=data.tenant_slug,
            tier="STARTER",
        )
        tenant = await TenantService.create_tenant(db, tenant_create)

        # Create Super Admin User for this Tenant
        admin_user = User(
            tenant_id=tenant.id,
            email=data.email.lower().strip(),
            hashed_password=get_password_hash(data.password),
            full_name=data.full_name,
            role=UserRole.SUPER_ADMIN.value,
            is_active=True,
        )
        db.add(admin_user)
        await db.flush()

        # Audit log creation
        audit = AuditLog(
            tenant_id=tenant.id,
            user_id=admin_user.id,
            actor_type="USER",
            action="TENANT_REGISTERED",
            target_entity="Tenant",
            target_id=tenant.id,
            diff_payload={"name": tenant.name, "slug": tenant.slug},
        )
        db.add(audit)
        await db.commit()
        await db.refresh(admin_user)

        return admin_user, tenant

    @staticmethod
    async def authenticate_user(
        db: AsyncSession, data: LoginRequest
    ) -> tuple[User, Tenant]:
        # Find user by email
        stmt = select(User).where(User.email == data.email.lower().strip())
        result = await db.execute(stmt)
        users = list(result.scalars().all())

        if not users:
            raise InvalidCredentialsException()

        target_user: Optional[User] = None
        if len(users) == 1 and not data.tenant_slug:
            target_user = users[0]
        elif data.tenant_slug:
            tenant = await TenantService.get_by_slug(db, data.tenant_slug)
            if not tenant:
                raise InvalidCredentialsException("Specified tenant not found.")
            for u in users:
                if u.tenant_id == tenant.id:
                    target_user = u
                    break
        else:
            target_user = users[0]

        if not target_user or not verify_password(data.password, target_user.hashed_password):
            raise InvalidCredentialsException()

        if not target_user.is_active:
            raise AIBOSException(
                status_code=403,
                code="USER_INACTIVE",
                message="User account is deactivated.",
            )

        tenant = await TenantService.get_by_id(db, target_user.tenant_id)
        if not tenant or not tenant.is_active:
            raise AIBOSException(
                status_code=403,
                code="TENANT_INACTIVE",
                message="Tenant organization is deactivated.",
            )

        return target_user, tenant
