from sqlalchemy import Column, String, Boolean, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import relationship
from app.models.base import TenantScopedModel


class Department(TenantScopedModel):
    __tablename__ = "departments"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_departments_tenant_code"),
    )

    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    code = Column(String(50), nullable=False, index=True)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    manager_agent_id = Column(String(36), nullable=True)

    # Relationships
    tenant = relationship("Tenant", back_populates="departments")
    agents = relationship("AgentInstance", back_populates="department", cascade="all, delete-orphan")
