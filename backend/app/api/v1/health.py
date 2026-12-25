from fastapi import APIRouter
from app.core.config import settings
from app.core.database import check_db_connection
from app.core.redis import check_redis_connection
from app.core.storage import get_storage_backend
from app.ai.llm_provider import LLMProviderRouter

router = APIRouter(prefix="/health", tags=["Health & Diagnostics"])


@router.get("", summary="Fast Liveness Probe")
async def liveness_probe():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
    }


@router.get("/ready", summary="Deep Readiness Probe (DB, Redis, Storage, LLM)")
async def readiness_probe():
    db_status = await check_db_connection()
    redis_status = await check_redis_connection()
    llm_status = await LLMProviderRouter.get_provider_status()
    storage = get_storage_backend()

    all_ready = db_status.get("connected", False) or redis_status.get("connected", False)
    return {
        "status": "ready" if all_ready else "degraded",
        "database": db_status,
        "redis": redis_status,
        "storage": {"backend": storage.backend_name},
        "llm": llm_status,
        "environment": settings.ENVIRONMENT,
    }
