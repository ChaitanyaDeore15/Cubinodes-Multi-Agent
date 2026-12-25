from sqlalchemy import Column, String, ForeignKey, Text, Integer, Float, JSON, DateTime
from sqlalchemy.orm import relationship
from app.models.base import TenantScopedModel


class Task(TenantScopedModel):
    """Business initiative or operational task executed by the multi-agent platform."""

    __tablename__ = "tasks"

    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    submitted_by_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    department_id = Column(String(36), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True, index=True)
    assigned_agent_id = Column(String(36), ForeignKey("agent_instances.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    status = Column(String(30), default="QUEUED", nullable=False, index=True)  # QUEUED, RUNNING, WAITING_APPROVAL, COMPLETED, FAILED, CANCELLED
    priority = Column(String(20), default="MEDIUM", nullable=False)  # LOW, MEDIUM, HIGH, CRITICAL
    execution_mode = Column(String(30), default="ORCHESTRATED", nullable=False)  # ORCHESTRATED, DEPARTMENT
    input_parameters = Column(JSON, default=dict, nullable=False)
    output_result = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)
    total_tokens = Column(Integer, default=0, nullable=False)
    estimated_cost_usd = Column(Float, default=0.0, nullable=False)
    duration_ms = Column(Integer, default=0, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    steps = relationship("TaskStep", back_populates="task", cascade="all, delete-orphan", order_by="TaskStep.step_number")
    artifacts = relationship("TaskArtifact", back_populates="task", cascade="all, delete-orphan")
    messages = relationship("AgentMessage", back_populates="task", cascade="all, delete-orphan")


class TaskStep(TenantScopedModel):
    """Granular execution step recorded inside a multi-agent workflow run."""

    __tablename__ = "task_steps"

    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    task_id = Column(String(36), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    agent_instance_id = Column(String(36), ForeignKey("agent_instances.id", ondelete="SET NULL"), nullable=True)
    agent_name = Column(String(150), nullable=False)
    department_code = Column(String(50), nullable=True)
    step_number = Column(Integer, nullable=False)
    step_type = Column(String(40), nullable=False)  # PLAN, THOUGHT, MEMORY_RETRIEVAL, TOOL_CALL, APPROVAL_GATE, HANDOFF, SYNTHESIS
    thought_process = Column(Text, nullable=True)
    tool_call = Column(JSON, nullable=True)
    tool_result = Column(JSON, nullable=True)
    status = Column(String(30), default="COMPLETED", nullable=False)  # RUNNING, WAITING_APPROVAL, COMPLETED, FAILED
    duration_ms = Column(Integer, default=0, nullable=False)

    task = relationship("Task", back_populates="steps")


class TaskArtifact(TenantScopedModel):
    """Structured deliverable produced by agents for a task."""

    __tablename__ = "task_artifacts"

    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    task_id = Column(String(36), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    artifact_type = Column(String(40), default="REPORT", nullable=False)  # REPORT, PROPOSAL, CODE_DIFF, SQL_QUERY, PLAN, EMAIL_DRAFT, DATA
    content = Column(Text, nullable=False)
    metadata_json = Column(JSON, default=dict, nullable=False)

    task = relationship("Task", back_populates="artifacts")


class AgentMessage(TenantScopedModel):
    """Structured inter-agent communication log for handoffs and escalations."""

    __tablename__ = "agent_messages"

    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    task_id = Column(String(36), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    from_agent_name = Column(String(150), nullable=False)
    to_agent_name = Column(String(150), nullable=False)
    department_code = Column(String(50), nullable=True)
    message_type = Column(String(40), nullable=False)  # DELEGATION, RESULT, QUESTION, ESCALATION, APPROVAL_NOTICE
    payload = Column(JSON, default=dict, nullable=False)

    task = relationship("Task", back_populates="messages")
