import hashlib
import json
from typing import Any, Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from app.models.audit import AuditLog


GENESIS_HASH = "0" * 64


def _compute_entry_hash(
    prev_hash: str,
    tenant_id: str,
    actor_type: str,
    action: str,
    target_entity: Optional[str],
    target_id: Optional[str],
    diff_payload: Dict[str, Any],
) -> str:
    body = {
        "prev_hash": prev_hash,
        "tenant_id": tenant_id,
        "actor_type": actor_type,
        "action": action,
        "target_entity": target_entity,
        "target_id": target_id,
        "diff_payload": diff_payload,
    }
    serialized = json.dumps(body, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


class AuditService:
    @staticmethod
    async def log(
        db: AsyncSession,
        *,
        tenant_id: str,
        action: str,
        actor_type: str = "USER",
        user_id: Optional[str] = None,
        actor_name: Optional[str] = None,
        target_entity: Optional[str] = None,
        target_id: Optional[str] = None,
        diff_payload: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        commit: bool = False,
    ) -> AuditLog:
        payload = diff_payload or {}

        # Fetch latest entry hash in tenant chain
        prev_stmt = (
            select(AuditLog.entry_hash)
            .where(AuditLog.tenant_id == tenant_id)
            .order_by(desc(AuditLog.created_at), desc(AuditLog.id))
            .limit(1)
        )
        prev_result = await db.execute(prev_stmt)
        prev_hash = prev_result.scalar() or GENESIS_HASH

        entry_hash = _compute_entry_hash(
            prev_hash=prev_hash,
            tenant_id=tenant_id,
            actor_type=actor_type,
            action=action,
            target_entity=target_entity,
            target_id=target_id,
            diff_payload=payload,
        )

        entry = AuditLog(
            tenant_id=tenant_id,
            user_id=user_id,
            actor_type=actor_type,
            actor_name=actor_name,
            action=action,
            target_entity=target_entity,
            target_id=target_id,
            diff_payload=payload,
            ip_address=ip_address,
            prev_hash=prev_hash,
            entry_hash=entry_hash,
        )
        db.add(entry)
        if commit:
            await db.commit()
            await db.refresh(entry)
        else:
            await db.flush()
        return entry

    @staticmethod
    async def list_logs(
        db: AsyncSession,
        tenant_id: str,
        action: Optional[str] = None,
        actor_type: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[AuditLog]:
        stmt = select(AuditLog).where(AuditLog.tenant_id == tenant_id)
        if action:
            stmt = stmt.where(AuditLog.action == action)
        if actor_type:
            stmt = stmt.where(AuditLog.actor_type == actor_type)
        stmt = stmt.order_by(desc(AuditLog.created_at), desc(AuditLog.id)).offset(offset).limit(limit)
        res = await db.execute(stmt)
        return list(res.scalars().all())

    @staticmethod
    async def verify_chain(db: AsyncSession, tenant_id: str) -> Dict[str, Any]:
        """Verifies tamper-evidence of the tenant's audit hash chain."""
        stmt = (
            select(AuditLog)
            .where(AuditLog.tenant_id == tenant_id)
            .order_by(AuditLog.created_at.asc(), AuditLog.id.asc())
        )
        res = await db.execute(stmt)
        logs = list(res.scalars().all())
        if not logs:
            return {"valid": True, "entries_checked": 0, "broken_at_id": None}

        expected_prev = GENESIS_HASH
        for log in logs:
            if not log.entry_hash:
                # Legacy entry created before hash-chaining; reset anchor cleanly
                expected_prev = GENESIS_HASH
                continue
            if log.prev_hash != expected_prev:
                return {"valid": False, "entries_checked": len(logs), "broken_at_id": log.id, "reason": "prev_hash_mismatch"}
            recomputed = _compute_entry_hash(
                prev_hash=log.prev_hash,
                tenant_id=log.tenant_id,
                actor_type=log.actor_type,
                action=log.action,
                target_entity=log.target_entity,
                target_id=log.target_id,
                diff_payload=log.diff_payload or {},
            )
            if recomputed != log.entry_hash:
                return {"valid": False, "entries_checked": len(logs), "broken_at_id": log.id, "reason": "entry_hash_mismatch"}
            expected_prev = log.entry_hash

        return {"valid": True, "entries_checked": len(logs), "broken_at_id": None}
