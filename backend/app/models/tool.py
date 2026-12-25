from sqlalchemy import Column, String, Boolean, ForeignKey, Text, Integer, JSON, DateTime, UniqueConstraint
from app.models.base import TenantScopedModel


class ToolDefinition(TenantScopedModel):
    """Registry entry describing a governed tool callable through the Tool Gateway."""

    __tablename__ = "tool_definitions"
    __table_args__ = (
        UniqueConstraint("tenant_id", "name", name="uq_tool_definitions_tenant_name"),
    )

    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(120), nullable=False, index=True)
    display_name = Column(String(150), nullable=False)
    description = Column(Text, nullable=False)
    tier = Column(String(30), nullable=False, index=True)  # TIER_1_READ_ONLY, TIER_2_REVERSIBLE, TIER_3_CONSEQUENTIAL
    department_code = Column(String(50), nullable=True, index=True)
    adapter_type = Column(String(30), default="INTERNAL", nullable=False)  # INTERNAL, INTEGRATION
    integration_provider = Column(String(60), nullable=True)
    input_schema = Column(JSON, default=dict, nullable=False)
    requires_roles = Column(JSON, default=list, nullable=False)
    is_enabled = Column(Boolean, default=True, nullable=False)


class ToolExecution(TenantScopedModel):
    """Audited record of every tool execution routed through the Central Tool Gateway."""

    __tablename__ = "tool_executions"
    __table_args__ = (
        UniqueConstraint("tenant_id", "idempotency_key", name="uq_tool_executions_tenant_idem"),
    )

    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    task_id = Column(String(36), ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True, index=True)
    step_id = Column(String(36), nullable=True)
    agent_instance_id = Column(String(36), ForeignKey("agent_instances.id", ondelete="SET NULL"), nullable=True)
    tool_name = Column(String(120), nullable=False, index=True)
    idempotency_key = Column(String(64), nullable=False, index=True)
    execution_tier = Column(String(30), nullable=False)
    request_params = Column(JSON, default=dict, nullable=False)
    response_payload = Column(JSON, nullable=True)
    status = Column(String(30), nullable=False, index=True)  # PENDING_APPROVAL, COMPLETED, FAILED, REJECTED, EXPIRED
    error_message = Column(Text, nullable=True)
    execution_duration_ms = Column(Integer, default=0, nullable=False)
    approval_ticket_id = Column(String(36), nullable=True)
    requested_by_actor = Column(String(150), nullable=True)


class IntegrationConnection(TenantScopedModel):
    """External integration adapter configuration with encrypted credentials."""

    __tablename__ = "integration_connections"
    __table_args__ = (
        UniqueConstraint("tenant_id", "provider", name="uq_integration_tenant_provider"),
    )

    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    provider = Column(String(60), nullable=False, index=True)  # slack, hubspot, stripe, github, smtp, s3
    display_name = Column(String(120), nullable=False)
    category = Column(String(50), nullable=False)  # communication, crm, finance, engineering, storage
    status = Column(String(30), default="NOT_CONFIGURED", nullable=False)  # NOT_CONFIGURED, CONFIGURED, ERROR
    config_public = Column(JSON, default=dict, nullable=False)
    encrypted_credentials = Column(Text, nullable=True)
    last_error = Column(Text, nullable=True)
    last_verified_at = Column(DateTime(timezone=True), nullable=True)
