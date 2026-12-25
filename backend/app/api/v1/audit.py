from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.tenant import Tenant
from app.models.user import User
from app.schemas.common import APIResponse
from app.services.audit_service import AuditService
from app.api.deps import require_permission

router = APIRouter(prefix="/audit", tags=["Audit Logging & Compliance"])


@router.get("", response_model=APIResponse[List[Dict[str, Any]]])
async def list_audit_logs(
    action: Optional[str] = None,
    actor_type: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    ctx: tuple[User, Tenant] = Depends(require_permission("read:audit")),
    db: AsyncSession = Depends(get_db),
):
    _, tenant = ctx
    logs = await AuditService.list_logs(
        db, tenant.id, action=action, actor_type=actor_type, limit=limit, offset=offset
    )
    items = [
        {
            "id": l.id,
            "user_id": l.user_id,
            "actor_type": l.actor_type,
            "actor_name": l.actor_name,
            "action": l.action,
            "target_entity": l.target_entity,
            "target_id": l.target_id,
            "diff_payload": l.diff_payload,
            "prev_hash": l.prev_hash,
            "entry_hash": l.entry_hash,
            "created_at": l.created_at,
        }
        for l in logs
    ]
    return APIResponse(data=items)


@router.get("/verify", response_model=APIResponse[Dict[str, Any]])
async def verify_audit_chain(
    ctx: tuple[User, Tenant] = Depends(require_permission("read:audit")),
    db: AsyncSession = Depends(get_db),
):
    _, tenant = ctx
    result = await AuditService.verify_chain(db, tenant.id)
    return APIResponse(data=result)
