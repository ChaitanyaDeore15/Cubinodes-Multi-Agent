from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.exceptions import (
    AIBOSException,
    ApprovalExpiredException,
    EntityNotFoundException,
    PermissionDeniedException,
)
from app.models.approval import ApprovalTicket
from app.models.user import User
from app.ai.gateway.gateway import ToolGateway
from app.ai.orchestrator import MasterOrchestrator
from app.services.audit_service import AuditService


class ApprovalService:
    @staticmethod
    async def expire_overdue_tickets(db: AsyncSession, tenant_id: str) -> int:
        now = datetime.now(timezone.utc)
        res = await db.execute(
            select(ApprovalTicket).where(
                ApprovalTicket.tenant_id == tenant_id,
                ApprovalTicket.status == "PENDING",
            )
        )
        count = 0
        for ticket in res.scalars().all():
            expires = ticket.expires_at
            if expires.tzinfo is None:
                expires = expires.replace(tzinfo=timezone.utc)
            if now > expires:
                ticket.status = "EXPIRED"
                count += 1
        if count:
            await db.commit()
        return count

    @staticmethod
    async def list_tickets(
        db: AsyncSession, tenant_id: str, status_filter: Optional[str] = None
    ) -> List[ApprovalTicket]:
        await ApprovalService.expire_overdue_tickets(db, tenant_id)
        stmt = select(ApprovalTicket).where(ApprovalTicket.tenant_id == tenant_id)
        if status_filter:
            stmt = stmt.where(ApprovalTicket.status == status_filter.upper())
        stmt = stmt.order_by(ApprovalTicket.created_at.desc())
        res = await db.execute(stmt)
        return list(res.scalars().all())

    @staticmethod
    async def decide(
        db: AsyncSession,
        *,
        tenant_id: str,
        ticket_id: str,
        user: User,
        decision: str,
        reason: str,
    ) -> Dict[str, Any]:
        decision_upper = decision.upper()
        if decision_upper not in ("APPROVED", "REJECTED"):
            raise AIBOSException(status_code=422, code="INVALID_DECISION", message="Decision must be APPROVED or REJECTED.")

        res = await db.execute(
            select(ApprovalTicket).where(
                ApprovalTicket.id == ticket_id,
                ApprovalTicket.tenant_id == tenant_id,
            )
        )
        ticket = res.scalars().first()
        if not ticket:
            raise EntityNotFoundException("ApprovalTicket", ticket_id)

        if ticket.status != "PENDING":
            raise AIBOSException(
                status_code=409,
                code="TICKET_ALREADY_DECIDED",
                message=f"Ticket is already in status '{ticket.status}'.",
            )

        required_roles = ticket.required_roles or ["SUPER_ADMIN", "TENANT_ADMIN", "DEPT_HEAD"]
        if user.role not in required_roles:
            raise PermissionDeniedException(
                f"Role '{user.role}' cannot decide this approval ticket. Required: {', '.join(required_roles)}."
            )

        now = datetime.now(timezone.utc)
        expires = ticket.expires_at
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if now > expires:
            ticket.status = "EXPIRED"
            await db.commit()
            raise ApprovalExpiredException(ticket.id)

        ticket.status = decision_upper
        ticket.decided_by_user_id = user.id
        ticket.decision_reason = reason
        ticket.decided_at = now

        exec_status = None
        exec_error = None
        if decision_upper == "APPROVED":
            execution = await ToolGateway.execute_approved_ticket(
                db,
                tenant_id=tenant_id,
                ticket=ticket,
                approver_user_id=user.id,
                approver_name=user.full_name,
            )
            if execution:
                exec_status = execution.status
                exec_error = execution.error_message
        elif ticket.tool_execution_id:
            from app.models.tool import ToolExecution
            ex_res = await db.execute(
                select(ToolExecution).where(
                    ToolExecution.id == ticket.tool_execution_id,
                    ToolExecution.tenant_id == tenant_id,
                )
            )
            ex = ex_res.scalars().first()
            if ex:
                ex.status = "REJECTED"
                ex.error_message = reason or "Rejected by human reviewer"
                exec_status = "REJECTED"

        await AuditService.log(
            db,
            tenant_id=tenant_id,
            user_id=user.id,
            actor_type="USER",
            actor_name=user.full_name,
            action=f"APPROVAL_{decision_upper}",
            target_entity="ApprovalTicket",
            target_id=ticket.id,
            diff_payload={"action_name": ticket.action_name, "reason": reason, "execution_status": exec_status},
        )

        # Resume paused LangGraph workflow
        await MasterOrchestrator.resume_after_approval(
            db,
            tenant_id=tenant_id,
            ticket=ticket,
            decision=decision_upper,
            reason=reason,
            tool_execution_status=exec_status,
        )

        await db.commit()
        await db.refresh(ticket)
        return {
            "ticket": ticket,
            "execution_status": exec_status,
            "execution_error": exec_error,
        }
