import logging
import time
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
    AsyncEngine,
)
from sqlalchemy.orm import declarative_base
from sqlalchemy import text

from app.core.config import settings
from app.core.tenant_context import get_current_tenant_id

logger = logging.getLogger(__name__)

Base = declarative_base()

db_url = settings.get_database_url()

engine_kwargs = {"echo": False, "future": True}
if db_url.startswith("sqlite"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    engine_kwargs["pool_pre_ping"] = True

engine: AsyncEngine = create_async_engine(db_url, **engine_kwargs)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


async def apply_rls_tenant_context(session: AsyncSession, tenant_id: str | None) -> None:
    """Applies PostgreSQL session-local tenant variable for Row-Level Security."""
    if tenant_id and "postgresql" in str(session.bind.url if session.bind else engine.url):
        try:
            await session.execute(
                text("SELECT set_config('app.current_tenant_id', :tenant_id, true)"),
                {"tenant_id": str(tenant_id)},
            )
        except Exception as e:
            logger.warning("Failed to set RLS tenant session variable: %s", e)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency that yields an async database session with tenant context set."""
    async with AsyncSessionLocal() as session:
        tenant_id = get_current_tenant_id()
        if tenant_id:
            await apply_rls_tenant_context(session, str(tenant_id))
        try:
            yield session
        finally:
            await session.close()


async def check_db_connection() -> dict:
    """Verifies live database connectivity and returns latency."""
    start = time.time()
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        latency = round((time.time() - start) * 1000, 2)
        return {"connected": True, "latency_ms": latency, "dialect": engine.dialect.name}
    except Exception as e:
        logger.error("Database connection probe failed: %s", e)
        return {"connected": False, "error": str(e), "dialect": engine.dialect.name}
