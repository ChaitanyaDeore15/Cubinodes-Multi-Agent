from sqlalchemy import Column, String, Boolean, ForeignKey, Text, Integer, JSON, DateTime
from app.models.base import TenantScopedModel


class WorkflowDefinition(TenantScopedModel):
    """Reusable multi-department workflow template."""

    __tablename__ = "workflow_definitions"

    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    department_code = Column(String(50), nullable=True)
    graph_config = Column(JSON, default=dict, nullable=False)
    version = Column(Integer, default=1, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)


class WorkflowExecution(TenantScopedModel):
    """Persistent checkpoint state for a running or interrupted LangGraph workflow."""

    __tablename__ = "workflow_executions"

    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    workflow_id = Column(String(36), ForeignKey("workflow_definitions.id", ondelete="SET NULL"), nullable=True)
    task_id = Column(String(36), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    engine_type = Column(String(40), default="langgraph", nullable=False)
    status = Column(String(30), default="RUNNING", nullable=False, index=True)  # RUNNING, INTERRUPTED, COMPLETED, FAILED, CANCELLED
    current_node = Column(String(120), nullable=True)
    interrupted_at_node = Column(String(120), nullable=True)
    checkpoint_state = Column(JSON, default=dict, nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
