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

export interface SystemStatus {
  status: string;
  service: string;
  version: string;
  environment: string;
  database?: {
    connected: boolean;
    latency_ms: number;
    dialect?: string;
  };
  redis?: {
    connected: boolean;
    fallback_active?: boolean;
    latency_ms: number;
  };
}

export interface APIResponse<T> {
  success: boolean;
  data: T;
  meta: {
    timestamp: string;
    request_id?: string;
  };
}
