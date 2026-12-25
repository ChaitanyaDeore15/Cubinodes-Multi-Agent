from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.exceptions import EntityNotFoundException
from app.models.approval import ApprovalTicket
from app.models.tenant import Tenant
from app.models.user import User
from app.schemas.common import APIResponse
from app.services.approval_service import ApprovalService
from app.api.deps import get_current_tenant, get_current_user_and_tenant

router = APIRouter(prefix="/approvals", tags=["Human-in-the-Loop Approvals"])


class ApprovalDecisionRequest(BaseModel):
    decision: str = Field(..., description="APPROVED or REJECTED")
    reason: str = Field("", max_length=1000)


def _serialize_ticket(t: ApprovalTicket) -> Dict[str, Any]:
    return {
        "id": t.id,
        "task_id": t.task_id,
        "step_id": t.step_id,
        "tool_execution_id": t.tool_execution_id,
        "requested_by_agent_name": t.requested_by_agent_name,
        "action_name": t.action_name,
        "tier": t.tier,
        "action_payload": t.action_payload,
        "payload_hash": t.payload_hash,
        "reason_summary": t.reason_summary,
        "required_roles": t.required_roles,
        "status": t.status,
        "decided_by_user_id": t.decided_by_user_id,
        "decision_reason": t.decision_reason,
        "expires_at": t.expires_at,
        "decided_at": t.decided_at,
        "created_at": t.created_at,
    }


@router.get("", response_model=APIResponse[List[Dict[str, Any]]])
async def list_approvals(
    status: Optional[str] = None,
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    tickets = await ApprovalService.list_tickets(db, tenant.id, status_filter=status)
    return APIResponse(data=[_serialize_ticket(t) for t in tickets])


@router.get("/pending", response_model=APIResponse[List[Dict[str, Any]]])
async def list_pending_approvals(
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    tickets = await ApprovalService.list_tickets(db, tenant.id, status_filter="PENDING")
    return APIResponse(data=[_serialize_ticket(t) for t in tickets])


@router.get("/{ticket_id}", response_model=APIResponse[Dict[str, Any]])
async def get_approval_ticket(
    ticket_id: str,
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(ApprovalTicket).where(ApprovalTicket.id == ticket_id, ApprovalTicket.tenant_id == tenant.id)
    )
    t = res.scalars().first()
    if not t:
        raise EntityNotFoundException("ApprovalTicket", ticket_id)
    return APIResponse(data=_serialize_ticket(t))


@router.post("/{ticket_id}/decision", response_model=APIResponse[Dict[str, Any]])
async def decide_approval(
    ticket_id: str,
    payload: ApprovalDecisionRequest,
    ctx: tuple[User, Tenant] = Depends(get_current_user_and_tenant),
    db: AsyncSession = Depends(get_db),
):
    user, tenant = ctx
    result = await ApprovalService.decide(
        db,
        tenant_id=tenant.id,
        ticket_id=ticket_id,
        user=user,
        decision=payload.decision,
        reason=payload.reason,
    )
    return APIResponse(
        data={
            "ticket": _serialize_ticket(result["ticket"]),
            "execution_status": result["execution_status"],
            "execution_error": result["execution_error"],
        }
    )
