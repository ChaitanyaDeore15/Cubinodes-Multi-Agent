from sqlalchemy import Column, String, Boolean, ForeignKey, Text, Integer, Float, JSON, DateTime
from sqlalchemy.orm import relationship
from app.models.base import TenantScopedModel


class AgentDefinition(TenantScopedModel):
    """Configurable blueprint for Master, Supervisor, and Specialist agents."""

    __tablename__ = "agent_definitions"

    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(150), nullable=False)
    role_type = Column(String(30), nullable=False, index=True)  # MASTER, SUPERVISOR, SPECIALIST
    department_code = Column(String(50), nullable=True, index=True)
    description = Column(Text, nullable=True)
    system_prompt = Column(Text, nullable=False)
    model_provider = Column(String(50), default="openai", nullable=False)  # openai, anthropic, ollama
    model_name = Column(String(100), default="gpt-4o-mini", nullable=False)
    temperature = Column(Float, default=0.2, nullable=False)
    max_tokens = Column(Integer, default=2048, nullable=False)
    tools_allowed = Column(JSON, default=list, nullable=False)
    memory_scopes = Column(JSON, default=lambda: ["ENTERPRISE", "DEPARTMENT"], nullable=False)
    capabilities = Column(JSON, default=list, nullable=False)
    version = Column(Integer, default=1, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_by_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    # Relationships
    versions = relationship("AgentVersion", back_populates="definition", cascade="all, delete-orphan")
    instances = relationship("AgentInstance", back_populates="definition", cascade="all, delete-orphan")


class AgentVersion(TenantScopedModel):
    """Immutable snapshot of every AgentDefinition revision."""

    __tablename__ = "agent_versions"

    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    definition_id = Column(String(36), ForeignKey("agent_definitions.id", ondelete="CASCADE"), nullable=False, index=True)
    version = Column(Integer, nullable=False)
    system_prompt = Column(Text, nullable=False)
    model_provider = Column(String(50), nullable=False)
    model_name = Column(String(100), nullable=False)
    temperature = Column(Float, nullable=False)
    max_tokens = Column(Integer, nullable=False)
    tools_allowed = Column(JSON, default=list, nullable=False)
    memory_scopes = Column(JSON, default=list, nullable=False)
    change_note = Column(Text, nullable=True)
    created_by_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    definition = relationship("AgentDefinition", back_populates="versions")


class AgentInstance(TenantScopedModel):
    """Deployed runtime instance of an agent inside a specific department."""

    __tablename__ = "agent_instances"

    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    definition_id = Column(String(36), ForeignKey("agent_definitions.id", ondelete="CASCADE"), nullable=False, index=True)
    department_id = Column(String(36), ForeignKey("departments.id", ondelete="CASCADE"), nullable=True, index=True)
    instance_name = Column(String(150), nullable=False)
    status = Column(String(30), default="IDLE", nullable=False)  # IDLE, RUNNING, WAITING_APPROVAL, ERROR, DISABLED
    state_memory = Column(JSON, default=dict, nullable=False)
    last_active_at = Column(DateTime(timezone=True), nullable=True)

    definition = relationship("AgentDefinition", back_populates="instances")
    department = relationship("Department", back_populates="agents")
