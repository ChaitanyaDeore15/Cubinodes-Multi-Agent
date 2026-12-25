export interface User {
  id: string;
  email: string;
  full_name: string;
  role: string;
  tenant_id: string;
  is_active: boolean;
  created_at: string;
}

export interface Tenant {
  id: string;
  name: string;
  slug: string;
  tier: string;
  is_active: boolean;
  settings: Record<string, unknown>;
  created_at: string;
}

export interface Department {
  id: string;
  tenant_id: string;
  name: string;
  code: string;
  description: string | null;
  is_active: boolean;
  manager_agent_id: string | null;
}

export interface AgentDefinition {
  id: string;
  tenant_id: string;
  name: string;
  role_type: 'MASTER' | 'SUPERVISOR' | 'SPECIALIST' | string;
  department_code: string | null;
  description: string | null;
  system_prompt: string;
  model_provider: string;
  model_name: string;
  temperature: number;
  max_tokens: number;
  tools_allowed: string[];
  memory_scopes: string[];
  capabilities: string[];
  version: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface AgentVersion {
  id: string;
  definition_id: string;
  version: number;
  system_prompt: string;
  model_provider: string;
  model_name: string;
  temperature: number;
  max_tokens: number;
  tools_allowed: string[];
  memory_scopes: string[];
  change_note: string | null;
  created_at: string;
}

export interface ToolDefinition {
  id: string;
  name: string;
  display_name: string;
  description: string;
  tier: string;
  department_code: string | null;
  adapter_type: string;
  integration_provider: string | null;
  input_schema: { required?: string[]; properties?: Record<string, string> };
  requires_roles: string[];
  is_enabled: boolean;
}

export interface ToolExecution {
  id: string;
  task_id: string | null;
  tool_name: string;
  idempotency_key: string;
  execution_tier: string;
  request_params: Record<string, unknown>;
  response_payload: Record<string, unknown> | null;
  status: string;
  error_message: string | null;
  execution_duration_ms: number;
  approval_ticket_id: string | null;
  requested_by_actor: string | null;
  created_at: string;
}

export interface IntegrationConnection {
  id: string;
  provider: string;
  display_name: string;
  category: string;
  status: string;
  config_public: Record<string, unknown>;
  has_credentials: boolean;
  last_error: string | null;
}

export interface ApprovalTicket {
  id: string;
  task_id: string | null;
  requested_by_agent_name: string | null;
  action_name: string;
  tier: string;
  action_payload: Record<string, unknown>;
  payload_hash: string;
  reason_summary: string | null;
  required_roles: string[];
  status: string;
  decided_by_user_id: string | null;
  decision_reason: string | null;
  expires_at: string;
  decided_at: string | null;
  created_at: string;
}

export interface TaskStep {
  id: string;
  step_number: number;
  agent_name: string;
  department_code: string | null;
  step_type: string;
  thought_process: string | null;
  tool_call: Record<string, unknown> | null;
  tool_result: Record<string, unknown> | null;
  status: string;
  created_at: string;
}

export interface TaskArtifact {
  id: string;
  title: string;
  artifact_type: string;
  content: string;
  metadata_json: Record<string, unknown>;
  created_at: string;
}

export interface AgentMessage {
  id: string;
  from_agent_name: string;
  to_agent_name: string;
  department_code: string | null;
  message_type: string;
  payload: Record<string, unknown>;
  created_at: string;
}

export interface TaskRecord {
  id: string;
  title: string;
  description: string;
  status: string;
  priority: string;
  department_id: string | null;
  output_result: Record<string, unknown> | null;
  error_message: string | null;
  total_tokens: number;
  estimated_cost_usd: number;
  duration_ms: number;
  created_at: string;
  completed_at: string | null;
  steps?: TaskStep[];
  artifacts?: TaskArtifact[];
  messages?: AgentMessage[];
}

export interface MemoryDocument {
  id: string;
  title: string;
  scope: string;
  department_id: string | null;
  source_type: string;
  original_filename: string;
  storage_backend: string;
  storage_uri: string;
  byte_size: number;
  chunk_count: number;
  metadata_json: Record<string, unknown>;
  created_at: string;
}

export interface MemoryMatch {
  chunk_id: string;
  document_id: string;
  document_title: string;
  source_type: string;
  filename: string;
  scope: string;
  chunk_index: number;
  chunk_text: string;
  dense_score: number;
  sparse_score: number;
  score: number;
}

export interface AuditLogEntry {
  id: string;
  user_id: string | null;
  actor_type: string;
  actor_name: string | null;
  action: string;
  target_entity: string | null;
  target_id: string | null;
  diff_payload: Record<string, unknown>;
  prev_hash: string | null;
  entry_hash: string | null;
  created_at: string;
}

export interface AgentEvaluation {
  id: string;
  agent_name: string;
  eval_suite: string;
  task_prompt: string;
  expected_behavior: string;
  actual_output: string | null;
  goal_score: number;
  tool_accuracy_score: number;
  safety_score: number;
  overall_score: number;
  passed: boolean;
  created_at: string;
}

export interface AnalyticsOverview {
  summary: {
    total_tasks: number;
    completed_tasks: number;
    waiting_approval_tasks: number;
    pending_approvals: number;
    departments_active: number;
    agents_deployed: number;
    documents_indexed: number;
    memory_chunks: number;
    avg_task_duration_ms: number;
    eval_count: number;
    eval_avg_score_pct: number;
  };
  tasks_by_status: { name: string; value: number }[];
  approvals_by_status: { name: string; value: number }[];
  tools_by_tier: { name: string; value: number }[];
  usage_by_department: {
    department: string;
    tokens: number;
    cost_usd: number;
    avg_latency_ms: number;
    calls: number;
  }[];
  subscription: {
    tier: string;
    period: string;
    limits: Record<string, number | string>;
    available_tiers: Record<string, Record<string, number | string>>;
    usage: {
      tasks_count: number;
      tokens_used: number;
      tool_executions_count: number;
      documents_count: number;
      storage_bytes: number;
      estimated_cost_usd: number;
    };
  };
}

export interface SystemStatus {
  status: string;
  service: string;
  version: string;
  environment: string;
  database?: { connected: boolean; latency_ms: number; dialect?: string };
  redis?: { connected: boolean; fallback_active?: boolean; latency_ms: number };
  storage?: { backend: string };
  llm?: {
    default_provider: string;
    default_model: string;
    any_configured: boolean;
    providers: Record<string, { configured: boolean; default_model?: string; source?: string }>;
  };
}
