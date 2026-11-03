from fastapi import APIRouter
from app.core.config import settings
from app.core.database import check_db_connection
from app.core.redis import check_redis_connection

router = APIRouter(prefix="/health", tags=["Health & Diagnostics"])


@router.get("", summary="Fast Liveness Probe")
async def liveness_probe():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
    }


@router.get("/ready", summary="Deep Readiness Probe (DB & Redis)")
async def readiness_probe():
    db_status = await check_db_connection()
    redis_status = await check_redis_connection()

    all_ready = db_status.get("connected", False) or redis_status.get("connected", False)

    return {
        "status": "ready" if all_ready else "degraded",
        "database": db_status,
        "redis": redis_status,
        "environment": settings.ENVIRONMENT,
    }
