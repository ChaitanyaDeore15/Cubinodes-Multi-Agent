from typing import Any, Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.tool import IntegrationConnection
from app.core.security import encrypt_secret
from app.core.exceptions import EntityNotFoundException
from app.services.audit_service import AuditService


DEFAULT_INTEGRATIONS: List[Dict[str, Any]] = [
    {"provider": "openai", "display_name": "OpenAI API", "category": "llm", "config_public": {"default_model": "gpt-4o-mini"}},
    {"provider": "groq", "display_name": "Groq Cloud (OpenAI-compatible)", "category": "llm", "config_public": {"base_url": "https://api.groq.com/openai/v1", "default_model": "qwen/qwen3.8-27b"}},
    {"provider": "anthropic", "display_name": "Anthropic Claude", "category": "llm", "config_public": {"default_model": "claude-3-5-sonnet-20241022"}},
    {"provider": "slack", "display_name": "Slack Workspace", "category": "communication", "config_public": {"channel_prefix": "#aibos-"}},
    {"provider": "smtp", "display_name": "SMTP Email Relay", "category": "communication", "config_public": {"port": 587}},
    {"provider": "hubspot", "display_name": "HubSpot CRM", "category": "crm", "config_public": {}},
    {"provider": "stripe", "display_name": "Stripe Payments", "category": "finance", "config_public": {}},
    {"provider": "github", "display_name": "GitHub Repositories", "category": "engineering", "config_public": {}},
    {"provider": "s3", "display_name": "S3 / MinIO Object Store", "category": "storage", "config_public": {}},
]


class IntegrationService:
    @staticmethod
    async def seed_default_integrations(db: AsyncSession, tenant_id: str) -> None:
        res = await db.execute(
            select(IntegrationConnection).where(IntegrationConnection.tenant_id == tenant_id).limit(1)
        )
        if res.scalars().first():
            return
        for item in DEFAULT_INTEGRATIONS:
            db.add(
                IntegrationConnection(
                    tenant_id=tenant_id,
                    provider=item["provider"],
                    display_name=item["display_name"],
                    category=item["category"],
                    status="NOT_CONFIGURED",
                    config_public=item["config_public"],
                    encrypted_credentials=None,
                )
            )
        await db.flush()

    @staticmethod
    async def configure_integration(
        db: AsyncSession,
        *,
        tenant_id: str,
        user_id: Optional[str],
        provider: str,
        config_public: Dict[str, Any],
        secret_credentials: Optional[Dict[str, str]] = None,
    ) -> IntegrationConnection:
        import json
        res = await db.execute(
            select(IntegrationConnection).where(
                IntegrationConnection.tenant_id == tenant_id,
                IntegrationConnection.provider == provider,
            )
        )
        conn = res.scalars().first()
        if not conn:
            raise EntityNotFoundException("IntegrationConnection", provider)

        conn.config_public = {**(conn.config_public or {}), **config_public}
        if secret_credentials:
            conn.encrypted_credentials = encrypt_secret(json.dumps(secret_credentials))
            conn.status = "CONFIGURED"
        elif not conn.encrypted_credentials:
            conn.status = "NOT_CONFIGURED"

        await AuditService.log(
            db,
            tenant_id=tenant_id,
            user_id=user_id,
            action="INTEGRATION_UPDATED",
            target_entity="IntegrationConnection",
            target_id=conn.id,
            diff_payload={"provider": provider, "status": conn.status, "has_credentials": bool(conn.encrypted_credentials)},
        )
        await db.commit()
        await db.refresh(conn)
        return conn
