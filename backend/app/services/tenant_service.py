from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.tenant import Tenant
from app.models.department import Department
from app.schemas.tenant import TenantCreate


STANDARD_DEPARTMENTS = [
    ("Strategy", "STRATEGY", "Executive planning, OKR management, corporate strategy"),
    ("Finance", "FINANCE", "Financial forecasting, invoice audit, budget allocation"),
    ("Marketing", "MARKETING", "Brand strategy, SEO, content campaigns, social media"),
    ("Sales", "SALES", "Lead qualification, outreach pipelines, CRM management"),
    ("Human Resources", "HR", "Talent onboarding, recruiting, compliance & policies"),
    ("Operations", "OPERATIONS", "Resource management, workflow coordination, SLA tracking"),
    ("Customer Support", "SUPPORT", "Ticket triage, customer inquiry resolution, CSAT"),
    ("Technology", "TECHNOLOGY", "System architecture, code generation, CI/CD, DevOps"),
    ("Data Intelligence", "DATA", "Business intelligence, SQL analytics, metric dashboards"),
]


class TenantService:
    @staticmethod
    async def get_by_id(db: AsyncSession, tenant_id: str) -> Optional[Tenant]:
        stmt = select(Tenant).where(Tenant.id == tenant_id)
        result = await db.execute(stmt)
        return result.scalars().first()

    @staticmethod
    async def get_by_slug(db: AsyncSession, slug: str) -> Optional[Tenant]:
        stmt = select(Tenant).where(Tenant.slug == slug.lower().strip())
        result = await db.execute(stmt)
        return result.scalars().first()

    @staticmethod
    async def create_tenant(db: AsyncSession, data: TenantCreate) -> Tenant:
        tenant = Tenant(
            name=data.name,
            slug=data.slug.lower().strip(),
            tier=data.tier,
            settings=data.settings or {"approval_ttl_hours": 24, "auto_memory_retrieval": True},
        )
        db.add(tenant)
        await db.flush()

        # Seed initial standard 9 business departments for the new tenant
        for dept_name, code, desc in STANDARD_DEPARTMENTS:
            db.add(
                Department(
                    tenant_id=tenant.id,
                    name=dept_name,
                    code=code,
                    description=desc,
                    is_active=True,
                )
            )
        await db.flush()

        # Seed default agents, governed tools, and integration catalog
        from app.services.agent_service import AgentService
        from app.ai.gateway.registry import seed_default_tools
        from app.services.integration_service import IntegrationService

        await AgentService.seed_default_agents(db, tenant.id)
        await seed_default_tools(db, tenant.id)
        await IntegrationService.seed_default_integrations(db, tenant.id)

        await db.commit()
        await db.refresh(tenant)
        return tenant

    @staticmethod
    async def list_tenants(db: AsyncSession, skip: int = 0, limit: int = 100) -> List[Tenant]:
        stmt = select(Tenant).offset(skip).limit(limit)
        result = await db.execute(stmt)
        return list(result.scalars().all())
