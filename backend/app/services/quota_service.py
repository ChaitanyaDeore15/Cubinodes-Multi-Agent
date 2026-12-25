from datetime import datetime, timezone
from typing import Any, Dict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.tenant import Tenant, SubscriptionUsage
from app.core.exceptions import QuotaExceededException


TIER_LIMITS: Dict[str, Dict[str, Any]] = {
    "STARTER": {
        "display_name": "Starter",
        "price_monthly_usd": 49,
        "max_tasks_per_month": 250,
        "max_tokens_per_month": 500_000,
        "max_tool_executions_per_month": 1_000,
        "max_documents": 100,
        "max_storage_bytes": 100 * 1024 * 1024,  # 100 MB
        "max_agents": 25,
        "rate_limit_rpm": 60,
    },
    "PRO": {
        "display_name": "Professional",
        "price_monthly_usd": 249,
        "max_tasks_per_month": 2_500,
        "max_tokens_per_month": 5_000_000,
        "max_tool_executions_per_month": 15_000,
        "max_documents": 1_000,
        "max_storage_bytes": 2 * 1024 * 1024 * 1024,  # 2 GB
        "max_agents": 100,
        "rate_limit_rpm": 180,
    },
    "ENTERPRISE": {
        "display_name": "Enterprise",
        "price_monthly_usd": 999,
        "max_tasks_per_month": 50_000,
        "max_tokens_per_month": 100_000_000,
        "max_tool_executions_per_month": 250_000,
        "max_documents": 25_000,
        "max_storage_bytes": 50 * 1024 * 1024 * 1024,  # 50 GB
        "max_agents": 1_000,
        "rate_limit_rpm": 600,
    },
}


def current_period() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m")


def get_tier_limits(tier: str) -> Dict[str, Any]:
    return TIER_LIMITS.get((tier or "STARTER").upper(), TIER_LIMITS["STARTER"])


class QuotaService:
    @staticmethod
    async def get_or_create_usage(db: AsyncSession, tenant_id: str, period: str | None = None) -> SubscriptionUsage:
        p = period or current_period()
        stmt = select(SubscriptionUsage).where(
            SubscriptionUsage.tenant_id == tenant_id,
            SubscriptionUsage.period == p,
        )
        res = await db.execute(stmt)
        usage = res.scalars().first()
        if not usage:
            usage = SubscriptionUsage(
                tenant_id=tenant_id,
                period=p,
                tasks_count=0,
                tokens_used=0,
                tool_executions_count=0,
                documents_count=0,
                storage_bytes=0,
                estimated_cost_usd=0.0,
            )
            db.add(usage)
            await db.flush()
        return usage

    @staticmethod
    async def enforce_quota(db: AsyncSession, tenant: Tenant, resource: str, increment: int = 1) -> SubscriptionUsage:
        limits = get_tier_limits(tenant.tier)
        usage = await QuotaService.get_or_create_usage(db, tenant.id)

        mapping = {
            "tasks": ("tasks_count", "max_tasks_per_month"),
            "tokens": ("tokens_used", "max_tokens_per_month"),
            "tool_executions": ("tool_executions_count", "max_tool_executions_per_month"),
            "documents": ("documents_count", "max_documents"),
            "storage_bytes": ("storage_bytes", "max_storage_bytes"),
        }
        if resource in mapping:
            usage_field, limit_field = mapping[resource]
            current_val = int(getattr(usage, usage_field, 0) or 0)
            limit_val = int(limits[limit_field])
            if current_val + increment > limit_val:
                raise QuotaExceededException(resource=resource, limit=limit_val, current=current_val)
        return usage

    @staticmethod
    async def record_usage(
        db: AsyncSession,
        tenant_id: str,
        *,
        tasks: int = 0,
        tokens: int = 0,
        tool_executions: int = 0,
        documents: int = 0,
        storage_bytes: int = 0,
        cost_usd: float = 0.0,
    ) -> SubscriptionUsage:
        usage = await QuotaService.get_or_create_usage(db, tenant_id)
        usage.tasks_count = (usage.tasks_count or 0) + tasks
        usage.tokens_used = (usage.tokens_used or 0) + tokens
        usage.tool_executions_count = (usage.tool_executions_count or 0) + tool_executions
        usage.documents_count = (usage.documents_count or 0) + documents
        usage.storage_bytes = (usage.storage_bytes or 0) + storage_bytes
        usage.estimated_cost_usd = round((usage.estimated_cost_usd or 0.0) + cost_usd, 6)
        await db.flush()
        return usage
