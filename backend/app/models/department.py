from sqlalchemy import Column, String, Boolean, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.models.base import TenantScopedModel


class Department(TenantScopedModel):
    __tablename__ = "departments"

    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    code = Column(String(50), nullable=False, index=True)  # STRATEGY, FINANCE, MARKETING, SALES, etc.
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    manager_agent_id = Column(String(36), nullable=True)

    # Relationships
    tenant = relationship("Tenant", back_populates="departments")
