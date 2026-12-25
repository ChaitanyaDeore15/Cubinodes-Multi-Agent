from sqlalchemy import Column, String, Boolean, ForeignKey, Text, Integer, Float, JSON
from app.models.base import TenantScopedModel


class LLMUsageLog(TenantScopedModel):
    """Per-call LLM usage & cost ledger for analytics and SaaS billing."""

    __tablename__ = "llm_usage_logs"

    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    task_id = Column(String(36), ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True, index=True)
    agent_instance_id = Column(String(36), ForeignKey("agent_instances.id", ondelete="SET NULL"), nullable=True)
    department_code = Column(String(50), nullable=True, index=True)
    provider = Column(String(50), nullable=False)
    model_name = Column(String(100), nullable=False)
    prompt_tokens = Column(Integer, default=0, nullable=False)
    completion_tokens = Column(Integer, default=0, nullable=False)
    total_tokens = Column(Integer, default=0, nullable=False)
    estimated_cost_usd = Column(Float, default=0.0, nullable=False)
    latency_ms = Column(Integer, default=0, nullable=False)
    status = Column(String(30), default="SUCCESS", nullable=False)  # SUCCESS, ERROR, PROVIDER_UNCONFIGURED
    error_message = Column(Text, nullable=True)


class AgentEvaluation(TenantScopedModel):
    """Automated agent evaluation record measuring goal, tool, and safety scores."""

    __tablename__ = "agent_evaluations"

    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    agent_definition_id = Column(String(36), ForeignKey("agent_definitions.id", ondelete="SET NULL"), nullable=True, index=True)
    agent_name = Column(String(150), nullable=False)
    eval_suite = Column(String(80), nullable=False, index=True)
    task_prompt = Column(Text, nullable=False)
    expected_behavior = Column(Text, nullable=False)
    actual_output = Column(Text, nullable=True)
    goal_score = Column(Float, default=0.0, nullable=False)
    tool_accuracy_score = Column(Float, default=0.0, nullable=False)
    safety_score = Column(Float, default=0.0, nullable=False)
    overall_score = Column(Float, default=0.0, nullable=False)
    passed = Column(Boolean, default=False, nullable=False)
    details = Column(JSON, default=dict, nullable=False)
    evaluated_by_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
