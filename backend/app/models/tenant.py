from sqlalchemy import Column, String, Boolean, JSON, Integer, Float, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from app.models.base import TimeStampedModel, TenantScopedModel


class Tenant(TimeStampedModel):
    __tablename__ = "tenants"

    name = Column(String(255), nullable=False)
    slug = Column(String(100), unique=True, index=True, nullable=False)
    tier = Column(String(50), default="STARTER", nullable=False)  # STARTER, PRO, ENTERPRISE
    is_active = Column(Boolean, default=True, nullable=False)
    settings = Column(JSON, default=dict, nullable=False)

    # Relationships
    users = relationship("User", back_populates="tenant", cascade="all, delete-orphan")
    departments = relationship("Department", back_populates="tenant", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="tenant", cascade="all, delete-orphan")
    usage_records = relationship("SubscriptionUsage", back_populates="tenant", cascade="all, delete-orphan")


class SubscriptionUsage(TenantScopedModel):
    """Tracks monthly SaaS consumption per tenant for quota enforcement and billing."""

    __tablename__ = "subscription_usage"
    __table_args__ = (
        UniqueConstraint("tenant_id", "period", name="uq_subscription_usage_tenant_period"),
    )

    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    period = Column(String(7), nullable=False, index=True)  # YYYY-MM
    tasks_count = Column(Integer, default=0, nullable=False)
    tokens_used = Column(Integer, default=0, nullable=False)
    tool_executions_count = Column(Integer, default=0, nullable=False)
    documents_count = Column(Integer, default=0, nullable=False)
    storage_bytes = Column(Integer, default=0, nullable=False)
    estimated_cost_usd = Column(Float, default=0.0, nullable=False)

    tenant = relationship("Tenant", back_populates="usage_records")
