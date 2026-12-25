from fastapi import APIRouter
from app.api.v1.health import router as health_router
from app.api.v1.auth import router as auth_router
from app.api.v1.tenants import router as tenants_router
from app.api.v1.departments import router as departments_router
from app.api.v1.agents import router as agents_router
from app.api.v1.tools import router as tools_router
from app.api.v1.approvals import router as approvals_router
from app.api.v1.tasks import router as tasks_router
from app.api.v1.memory import router as memory_router
from app.api.v1.audit import router as audit_router
from app.api.v1.analytics import router as analytics_router

api_v1_router = APIRouter()

api_v1_router.include_router(health_router)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(tenants_router)
api_v1_router.include_router(departments_router)
api_v1_router.include_router(agents_router)
api_v1_router.include_router(tools_router)
api_v1_router.include_router(approvals_router)
api_v1_router.include_router(tasks_router)
api_v1_router.include_router(memory_router)
api_v1_router.include_router(audit_router)
api_v1_router.include_router(analytics_router)
