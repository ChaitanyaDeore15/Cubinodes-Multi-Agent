import time
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import settings
from app.core.exceptions import (
    AIBOSException,
    ApprovalExpiredException,
    EntityNotFoundException,
    PermissionDeniedException,
    PromptInjectionDetectedException,
)
from app.core.prompt_guard import scan_payload
from app.core.security import canonical_hash
from app.models.approval import ApprovalTicket
from app.models.tenant import Tenant
from app.models.tool import ToolDefinition, ToolExecution
from app.services.audit_service import AuditService
from app.services.quota_service import QuotaService
from app.ai.gateway.registry import TOOL_HANDLERS


def _validate_params(schema: Dict[str, Any], params: Dict[str, Any]) -> None:
    required = schema.get("required", [])
    missing = [key for key in required if key not in params or params[key] in (None, "")]
    if missing:
        raise AIBOSException(
            status_code=422,
            code="TOOL_SCHEMA_INVALID",
            message=f"Missing required tool parameters: {', '.join(missing)}",
            details={"missing": missing},
        )
    props = schema.get("properties", {})
    for key, expected_type in props.items():
        if key not in params or params[key] is None:
            continue
        val = params[key]
        if expected_type == "number" and not isinstance(val, (int, float)):
            raise AIBOSException(
                status_code=422,
                code="TOOL_SCHEMA_INVALID",
                message=f"Parameter '{key}' must be a number.",
            )
        if expected_type == "int" and (not isinstance(val, int) or isinstance(val, bool)):
            raise AIBOSException(
                status_code=422,
                code="TOOL_SCHEMA_INVALID",
                message=f"Parameter '{key}' must be an integer.",
            )


class ToolGateway:
    """Central policy-enforced gateway for every tool call (zero direct agent tool access)."""

    @staticmethod
    async def execute(
        db: AsyncSession,
        *,
        tenant: Tenant,
        tool_name: str,
        params: Dict[str, Any],
        actor_name: str = "SYSTEM",
        actor_user_id: Optional[str] = None,
        actor_role: Optional[str] = None,
        agent_instance_id: Optional[str] = None,
        allowed_tools_acl: Optional[List[str]] = None,
        task_id: Optional[str] = None,
        step_id: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        # 1. Lookup tool definition strictly inside tenant
        t_res = await db.execute(
            select(ToolDefinition).where(
                ToolDefinition.tenant_id == tenant.id,
                ToolDefinition.name == tool_name,
            )
        )
        tool_def = t_res.scalars().first()
        if not tool_def:
            raise EntityNotFoundException("ToolDefinition", tool_name)
        if not tool_def.is_enabled:
            raise PermissionDeniedException(f"Tool '{tool_name}' is disabled for this tenant.")

        # 2. Enforce agent ACL (if invoked by an agent)
        if allowed_tools_acl is not None and tool_name not in allowed_tools_acl:
            raise PermissionDeniedException(
                f"Agent '{actor_name}' is not authorized to invoke tool '{tool_name}'."
            )

        # 3. Prompt injection protection on tool arguments
        guard = scan_payload(params)
        if not guard.is_safe and settings.PROMPT_INJECTION_BLOCKING:
            await AuditService.log(
                db,
                tenant_id=tenant.id,
                user_id=actor_user_id,
                actor_type="AGENT" if agent_instance_id else "USER",
                actor_name=actor_name,
                action="TOOL_PROMPT_INJECTION_BLOCKED",
                target_entity="ToolDefinition",
                target_id=tool_def.id,
                diff_payload={"tool_name": tool_name, "matched_rules": guard.matched_rules},
                commit=True,
            )
            raise PromptInjectionDetectedException(guard.matched_rules)

        # 4. Input schema validation
        _validate_params(tool_def.input_schema or {}, params)

        # 5. Quota enforcement
        await QuotaService.enforce_quota(db, tenant, "tool_executions", increment=1)

        # 6. Idempotency check
        idem_key = idempotency_key or canonical_hash(
            {"tenant_id": tenant.id, "tool_name": tool_name, "params": params, "task_id": task_id}
        )
        existing_res = await db.execute(
            select(ToolExecution).where(
                ToolExecution.tenant_id == tenant.id,
                ToolExecution.idempotency_key == idem_key,
            )
        )
        existing_exec = existing_res.scalars().first()
        if existing_exec:
            return {
                "execution_id": existing_exec.id,
                "tool_name": existing_exec.tool_name,
                "tier": existing_exec.execution_tier,
                "status": existing_exec.status,
                "idempotent_replay": True,
                "approval_ticket_id": existing_exec.approval_ticket_id,
                "result": existing_exec.response_payload,
                "error": existing_exec.error_message,
            }

        # 7. Tier 3 Consequential Action -> ALWAYS pause & require explicit human approval
        if tool_def.tier == "TIER_3_CONSEQUENTIAL":
            payload_hash = canonical_hash({"tool_name": tool_name, "params": params})
            ttl_hours = int((tenant.settings or {}).get("approval_ttl_hours", settings.APPROVAL_DEFAULT_TTL_HOURS))
            expires_at = datetime.now(timezone.utc) + timedelta(hours=ttl_hours)

            execution = ToolExecution(
                tenant_id=tenant.id,
                task_id=task_id,
                step_id=step_id,
                agent_instance_id=agent_instance_id,
                tool_name=tool_name,
                idempotency_key=idem_key,
                execution_tier=tool_def.tier,
                request_params=params,
                status="PENDING_APPROVAL",
                requested_by_actor=actor_name,
            )
            db.add(execution)
            await db.flush()

            ticket = ApprovalTicket(
                tenant_id=tenant.id,
                task_id=task_id,
                step_id=step_id,
                tool_execution_id=execution.id,
                requested_by_agent_name=actor_name,
                action_name=tool_name,
                tier=tool_def.tier,
                action_payload=params,
                payload_hash=payload_hash,
                reason_summary=f"Tier 3 consequential action '{tool_def.display_name}' requested by {actor_name}.",
                required_roles=tool_def.requires_roles or ["SUPER_ADMIN", "TENANT_ADMIN", "DEPT_HEAD"],
                status="PENDING",
                expires_at=expires_at,
            )
            db.add(ticket)
            await db.flush()

            execution.approval_ticket_id = ticket.id
            await AuditService.log(
                db,
                tenant_id=tenant.id,
                user_id=actor_user_id,
                actor_type="AGENT" if agent_instance_id else "USER",
                actor_name=actor_name,
                action="APPROVAL_TICKET_CREATED",
                target_entity="ApprovalTicket",
                target_id=ticket.id,
                diff_payload={"tool_name": tool_name, "payload_hash": payload_hash, "expires_at": expires_at.isoformat()},
            )
            await QuotaService.record_usage(db, tenant.id, tool_executions=1)
            await db.commit()
            return {
                "execution_id": execution.id,
                "tool_name": tool_name,
                "tier": tool_def.tier,
                "status": "PENDING_APPROVAL",
                "idempotent_replay": False,
                "approval_ticket_id": ticket.id,
                "expires_at": expires_at.isoformat(),
                "result": None,
            }

        # 8. Tier 1 (Read-Only) / Tier 2 (Reversible) autonomous execution
        handler = TOOL_HANDLERS.get(tool_name)
        if not handler:
            raise AIBOSException(status_code=501, code="TOOL_HANDLER_MISSING", message=f"No handler bound for '{tool_name}'.")

        start = time.time()
        execution = ToolExecution(
            tenant_id=tenant.id,
            task_id=task_id,
            step_id=step_id,
            agent_instance_id=agent_instance_id,
            tool_name=tool_name,
            idempotency_key=idem_key,
            execution_tier=tool_def.tier,
            request_params=params,
            status="RUNNING",
            requested_by_actor=actor_name,
        )
        db.add(execution)
        await db.flush()

        try:
            output = await handler(db, tenant.id, params)
            duration = int((time.time() - start) * 1000)
            execution.status = "COMPLETED"
            execution.response_payload = output
            execution.execution_duration_ms = duration
        except Exception as exc:
            duration = int((time.time() - start) * 1000)
            execution.status = "FAILED"
            execution.error_message = str(exc)
            execution.execution_duration_ms = duration

        await AuditService.log(
            db,
            tenant_id=tenant.id,
            user_id=actor_user_id,
            actor_type="AGENT" if agent_instance_id else "USER",
            actor_name=actor_name,
            action="TOOL_EXECUTED",
            target_entity="ToolExecution",
            target_id=execution.id,
            diff_payload={"tool_name": tool_name, "tier": tool_def.tier, "status": execution.status},
        )
        await QuotaService.record_usage(db, tenant.id, tool_executions=1)
        await db.commit()
        return {
            "execution_id": execution.id,
            "tool_name": tool_name,
            "tier": tool_def.tier,
            "status": execution.status,
            "idempotent_replay": False,
            "duration_ms": execution.execution_duration_ms,
            "result": execution.response_payload,
            "error": execution.error_message,
        }

    @staticmethod
    async def execute_approved_ticket(
        db: AsyncSession,
        *,
        tenant_id: str,
        ticket: ApprovalTicket,
        approver_user_id: str,
        approver_name: str,
    ) -> Optional[ToolExecution]:
        """Executes a Tier 3 tool call ONLY after verifying ticket hash and expiration."""
        now = datetime.now(timezone.utc)
        expires = ticket.expires_at
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if now > expires:
            ticket.status = "EXPIRED"
            await db.commit()
            raise ApprovalExpiredException(ticket.id)

        expected_hash = canonical_hash({"tool_name": ticket.action_name, "params": ticket.action_payload})
        if expected_hash != ticket.payload_hash:
            raise AIBOSException(
                status_code=409,
                code="PAYLOAD_HASH_MISMATCH",
                message="Approval payload integrity check failed; action refused.",
            )

        if not ticket.tool_execution_id:
            return None

        ex_res = await db.execute(
            select(ToolExecution).where(
                ToolExecution.id == ticket.tool_execution_id,
                ToolExecution.tenant_id == tenant_id,
            )
        )
        execution = ex_res.scalars().first()
        if not execution:
            return None

        handler = TOOL_HANDLERS.get(ticket.action_name)
        start = time.time()
        try:
            if not handler:
                raise RuntimeError(f"No handler registered for '{ticket.action_name}'.")
            output = await handler(db, tenant_id, ticket.action_payload)
            execution.status = "COMPLETED"
            execution.response_payload = output
        except Exception as exc:
            execution.status = "FAILED"
            execution.error_message = str(exc)
        execution.execution_duration_ms = int((time.time() - start) * 1000)

        await AuditService.log(
            db,
            tenant_id=tenant_id,
            user_id=approver_user_id,
            actor_type="USER",
            actor_name=approver_name,
            action="APPROVED_TOOL_EXECUTED",
            target_entity="ToolExecution",
            target_id=execution.id,
            diff_payload={"ticket_id": ticket.id, "tool_name": ticket.action_name, "status": execution.status},
        )
        await db.flush()
        return execution
