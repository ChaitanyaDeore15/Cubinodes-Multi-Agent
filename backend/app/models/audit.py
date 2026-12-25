from sqlalchemy import Column, String, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.models.base import TenantScopedModel


class AuditLog(TenantScopedModel):
    """Immutable, SHA-256 hash-chained audit trail per tenant."""

    __tablename__ = "audit_logs"

    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    actor_type = Column(String(50), default="USER", nullable=False)  # USER, AGENT, SYSTEM
    actor_name = Column(String(150), nullable=True)
    action = Column(String(100), nullable=False, index=True)
    target_entity = Column(String(100), nullable=True)
    target_id = Column(String(36), nullable=True)
    diff_payload = Column(JSON, default=dict, nullable=False)
    ip_address = Column(String(45), nullable=True)
    prev_hash = Column(String(64), nullable=True)
    entry_hash = Column(String(64), nullable=True, index=True)

    # Relationships
    tenant = relationship("Tenant", back_populates="audit_logs")
    user = relationship("User", back_populates="audit_logs")
