from sqlalchemy import Column, String, ForeignKey, Text, JSON, DateTime
from app.models.base import TenantScopedModel


class ApprovalTicket(TenantScopedModel):
    """Action-specific Human-in-the-Loop approval gate for Tier 3 consequential actions."""

    __tablename__ = "approval_tickets"

    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    task_id = Column(String(36), ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True, index=True)
    step_id = Column(String(36), nullable=True)
    tool_execution_id = Column(String(36), nullable=True, index=True)
    requested_by_agent_name = Column(String(150), nullable=True)
    action_name = Column(String(120), nullable=False, index=True)
    tier = Column(String(30), default="TIER_3_CONSEQUENTIAL", nullable=False)
    action_payload = Column(JSON, default=dict, nullable=False)
    payload_hash = Column(String(64), nullable=False)  # Binds approval cryptographically to exact payload
    reason_summary = Column(Text, nullable=True)
    required_roles = Column(JSON, default=lambda: ["SUPER_ADMIN", "TENANT_ADMIN", "DEPT_HEAD"], nullable=False)
    status = Column(String(20), default="PENDING", nullable=False, index=True)  # PENDING, APPROVED, REJECTED, EXPIRED
    decided_by_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    decision_reason = Column(Text, nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    decided_at = Column(DateTime(timezone=True), nullable=True)
