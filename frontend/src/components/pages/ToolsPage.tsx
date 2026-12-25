import React, { useRef, useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { APIClient } from '../../api/client';
import { IntegrationConnection, ToolDefinition, ToolExecution } from '../../types';
import { useAuthStore } from '../../stores/authStore';
import { Wrench, Play, Plug, KeyRound, AlertCircle, ArrowUpRight } from 'lucide-react';

const DEFAULT_PARAMS_BY_TOOL: Record<string, Record<string, unknown>> = {
  search_business_memory: { query: 'enterprise pricing policy', top_k: 5 },
  list_departments: {},
  analyze_metrics_summary: {},
  execute_readonly_query: { sql: 'SELECT id, title, status FROM tasks LIMIT 10' },
  create_internal_note: {
    title: 'Executive Note',
    content: 'Review Q4 operating margin targets with Finance.',
  },
  calculate_financial_metrics: {
    revenue: 120000,
    cost: 45000,
    customers: 120,
    monthly_burn: 15000,
    cash_balance: 300000,
  },
  draft_campaign_brief: {
    campaign_name: 'Q4 Enterprise Launch',
    objective: 'Generate qualified enterprise demos',
    budget: 25000,
  },
  draft_sales_proposal: {
    account_name: 'Acme Corp',
    scope: 'Annual Enterprise Platform License',
    estimated_value: 24000,
  },
  generate_technical_spec: {
    component: 'Billing Webhook Handler',
    requirements: 'Idempotent event handling with retry backoff and audit logging',
  },
  send_external_email: {
    to: 'prospect@company.com',
    subject: 'Enterprise Proposal Follow-up',
    body: 'Sharing our proposed rollout schedule for your review.',
  },
  stage_payment_voucher: {
    vendor: 'Cloud Hosting Inc',
    amount_usd: 2500,
    memo: 'Monthly infrastructure invoice',
  },
  publish_social_broadcast: {
    channel: '#announcements',
    message: 'Excited to share our Q4 platform update!',
  },
  update_crm_record: {
    deal_id: 'DEAL-1042',
    stage: 'NEGOTIATION',
  },
  trigger_deployment: {
    service: 'core-api',
    version: '1.0.0',
  },
};

function buildTemplateForTool(tool: ToolDefinition): Record<string, unknown> {
  if (DEFAULT_PARAMS_BY_TOOL[tool.name]) {
    return DEFAULT_PARAMS_BY_TOOL[tool.name];
  }
  const template: Record<string, unknown> = {};
  const required = tool.input_schema?.required || [];
  const props = tool.input_schema?.properties || {};
  for (const key of required) {
    const t = props[key];
    template[key] = t === 'number' || t === 'int' ? 0 : '';
  }
  return template;
}

export const ToolsPage: React.FC = () => {
  const { isAuthenticated } = useAuthStore();
  const qc = useQueryClient();
  const runnerRef = useRef<HTMLDivElement>(null);
  const [selectedTool, setSelectedTool] = useState('calculate_financial_metrics');
  const [paramsJson, setParamsJson] = useState(
    JSON.stringify(DEFAULT_PARAMS_BY_TOOL.calculate_financial_metrics, null, 2)
  );
  const [execResult, setExecResult] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [apiKeyInputs, setApiKeyInputs] = useState<Record<string, string>>({});

  const { data: tools = [] } = useQuery<ToolDefinition[]>({
    queryKey: ['tools'],
    queryFn: () => APIClient.get<ToolDefinition[]>('/tools'),
    enabled: isAuthenticated,
  });

  const { data: executions = [] } = useQuery<ToolExecution[]>({
    queryKey: ['tool-executions'],
    queryFn: () => APIClient.get<ToolExecution[]>('/tools/executions'),
    enabled: isAuthenticated,
  });

  const { data: integrations = [] } = useQuery<IntegrationConnection[]>({
    queryKey: ['integrations'],
    queryFn: () => APIClient.get<IntegrationConnection[]>('/tools/integrations'),
    enabled: isAuthenticated,
  });

  const handleSelectTool = (toolName: string) => {
    setSelectedTool(toolName);
    setError(null);
    setExecResult(null);
    const found = tools.find((t) => t.name === toolName);
    const template = found
      ? buildTemplateForTool(found)
      : DEFAULT_PARAMS_BY_TOOL[toolName] || {};
    setParamsJson(JSON.stringify(template, null, 2));
  };

  const runMutation = useMutation({
    mutationFn: () => {
      let parsed: Record<string, unknown>;
      try {
        parsed = JSON.parse(paramsJson);
      } catch {
        throw new Error('Parameters must be valid JSON.');
      }
      return APIClient.post('/tools/execute', { tool_name: selectedTool, params: parsed });
    },
    onSuccess: (res) => {
      setError(null);
      setExecResult(JSON.stringify(res, null, 2));
      qc.invalidateQueries({ queryKey: ['tool-executions'] });
      qc.invalidateQueries({ queryKey: ['approvals'] });
    },
    onError: (err: Error) => setError(err.message),
  });

  const saveIntegrationMutation = useMutation({
    mutationFn: ({ provider, apiKey }: { provider: string; apiKey: string }) =>
      APIClient.put(`/tools/integrations/${provider}`, {
        config_public: {},
        secret_credentials: { api_key: apiKey },
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['integrations'] });
      setApiKeyInputs({});
    },
    onError: (err: Error) => setError(err.message),
  });

  if (!isAuthenticated) {
    return (
      <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-8 text-center text-sm text-slate-400">
        Sign in to manage governed actions and connected integrations.
      </div>
    );
  }

  const tierLabel = (tier: string) => {
    if (tier.includes('TIER_1')) return 'Read-Only';
    if (tier.includes('TIER_2')) return 'Internal';
    return 'Approval Required';
  };

  const tierColor = (tier: string) => {
    if (tier.includes('TIER_1')) return 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30';
    if (tier.includes('TIER_2')) return 'bg-sky-500/15 text-sky-300 border-sky-500/30';
    return 'bg-amber-500/15 text-amber-300 border-amber-500/30';
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white">Tool Gateway & Integrations</h2>
        <p className="text-xs text-slate-400 mt-1">
          Every automated action passes through centralized validation, safety screening, duplicate protection, and approval controls.
        </p>
      </div>

      {error && (
        <div className="p-3 bg-rose-950/40 border border-rose-800/60 rounded-lg text-rose-300 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Action Runner */}
      <div ref={runnerRef} className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 space-y-3">
        <h3 className="text-sm font-semibold text-white flex items-center gap-2">
          <Wrench className="w-4 h-4 text-teal-400" /> Action Execution Console
        </h3>
        <div className="space-y-3">
          <div>
            <label className="block text-[11px] text-slate-400 mb-1">Select Action</label>
            <select
              value={selectedTool}
              onChange={(e) => handleSelectTool(e.target.value)}
              className="w-full md:w-1/2 bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-100 focus:border-teal-500 focus:outline-none"
            >
              {tools.map((t) => (
                <option key={t.id} value={t.name}>
                  {t.display_name} — {t.name} ({tierLabel(t.tier)})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-[11px] text-slate-400 mb-1">Action Parameters (JSON — auto-filled when you switch actions)</label>
            <textarea
              rows={4}
              value={paramsJson}
              onChange={(e) => setParamsJson(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-xs font-mono text-slate-100 focus:border-teal-500 focus:outline-none"
            />
          </div>
        </div>
        <button
          onClick={() => runMutation.mutate()}
          disabled={runMutation.isPending}
          className="px-4 py-1.5 rounded-lg bg-teal-500 hover:bg-teal-400 disabled:opacity-50 text-slate-950 font-semibold text-xs flex items-center gap-1.5"
        >
          <Play className="w-3.5 h-3.5" /> {runMutation.isPending ? 'Executing...' : 'Execute Action'}
        </button>
        {execResult && (
          <pre className="bg-slate-950 border border-slate-800 rounded-lg p-3 text-xs font-mono text-emerald-300 overflow-x-auto">
            {execResult}
          </pre>
        )}
      </div>

      {/* Action Catalog */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
        {tools.map((t) => (
          <div
            key={t.id}
            className={`bg-slate-900/40 border rounded-xl p-4 flex flex-col justify-between gap-3 transition ${
              selectedTool === t.name ? 'border-teal-500/60 bg-teal-500/5' : 'border-slate-800 hover:border-slate-700'
            }`}
          >
            <div className="space-y-2">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="text-xs font-semibold text-white">{t.display_name}</div>
                  <div className="text-[10px] font-mono text-slate-500">{t.name}</div>
                </div>
                <span className={`text-[10px] font-medium px-1.5 py-0.5 rounded border shrink-0 ${tierColor(t.tier)}`}>
                  {tierLabel(t.tier)}
                </span>
              </div>
              <p className="text-[11px] text-slate-400">{t.description}</p>
            </div>
            <div className="flex items-center justify-between pt-2 border-t border-slate-800/60">
              <span className="text-[10px] font-mono text-slate-500 truncate">
                Req: {(t.input_schema.required || []).join(', ') || 'none'}
              </span>
              <button
                type="button"
                onClick={() => {
                  handleSelectTool(t.name);
                  runnerRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
                }}
                className="text-[11px] text-teal-400 hover:text-teal-300 font-medium flex items-center gap-0.5 shrink-0"
              >
                Use <ArrowUpRight className="w-3 h-3" />
              </button>
            </div>
          </div>
        ))}
      </div>

      {/* Connected Integrations */}
      <div className="space-y-3">
        <h3 className="text-sm font-semibold text-white flex items-center gap-2">
          <Plug className="w-4 h-4 text-teal-400" /> Connected Integrations (Encrypted Credentials)
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {integrations.map((c) => (
            <div key={c.id} className="bg-slate-900/40 border border-slate-800 rounded-xl p-4 space-y-2">
              <div className="flex items-center justify-between">
                <div>
                  <span className="text-xs font-semibold text-white">{c.display_name}</span>
                  <span className="ml-2 text-[10px] uppercase tracking-wider text-slate-500">{c.category}</span>
                </div>
                <span
                  className={`text-[10px] font-mono px-1.5 py-0.5 rounded border ${
                    c.status === 'CONFIGURED'
                      ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                      : 'bg-slate-800 text-slate-400 border-slate-700'
                  }`}
                >
                  {c.status}
                </span>
              </div>
              <div className="flex gap-2">
                <input
                  type="password"
                  placeholder="Enter API key or access token"
                  value={apiKeyInputs[c.provider] || ''}
                  onChange={(e) => setApiKeyInputs({ ...apiKeyInputs, [c.provider]: e.target.value })}
                  className="flex-1 bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1.5 text-xs text-slate-100"
                />
                <button
                  onClick={() =>
                    apiKeyInputs[c.provider] &&
                    saveIntegrationMutation.mutate({ provider: c.provider, apiKey: apiKeyInputs[c.provider] })
                  }
                  className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-teal-300 text-xs flex items-center gap-1"
                >
                  <KeyRound className="w-3 h-3" /> Save
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Execution History */}
      {executions.length > 0 && (
        <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-4 space-y-2 overflow-x-auto">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">Recent Action Executions</h3>
          <table className="w-full text-left text-xs">
            <thead className="text-slate-500 font-mono text-[10px] border-b border-slate-800">
              <tr>
                <th className="py-2">Action</th>
                <th>Policy</th>
                <th>Actor</th>
                <th>Status</th>
                <th>Duration</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {executions.slice(0, 15).map((e) => (
                <tr key={e.id}>
                  <td className="py-2 font-mono text-slate-200">{e.tool_name}</td>
                  <td className="text-[11px] text-slate-400">{tierLabel(e.execution_tier)}</td>
                  <td className="text-slate-300">{e.requested_by_actor}</td>
                  <td className="font-mono text-[10px] text-teal-300">{e.status}</td>
                  <td className="font-mono text-slate-400">{e.execution_duration_ms}ms</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
