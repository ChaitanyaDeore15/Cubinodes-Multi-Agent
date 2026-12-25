import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { APIClient } from '../../api/client';
import { IntegrationConnection, ToolDefinition, ToolExecution } from '../../types';
import { useAuthStore } from '../../stores/authStore';
import { Wrench, Play, Plug, KeyRound, AlertCircle } from 'lucide-react';

export const ToolsPage: React.FC = () => {
  const { isAuthenticated } = useAuthStore();
  const qc = useQueryClient();
  const [selectedTool, setSelectedTool] = useState('calculate_financial_metrics');
  const [paramsJson, setParamsJson] = useState('{"revenue": 120000, "cost": 45000, "customers": 120}');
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

  const runMutation = useMutation({
    mutationFn: () => APIClient.post('/tools/execute', { tool_name: selectedTool, params: JSON.parse(paramsJson) }),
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
        Sign in to access the Central Tool Gateway and Integration Adapters.
      </div>
    );
  }

  const tierColor = (tier: string) => {
    if (tier.includes('TIER_1')) return 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30';
    if (tier.includes('TIER_2')) return 'bg-sky-500/15 text-sky-300 border-sky-500/30';
    return 'bg-amber-500/15 text-amber-300 border-amber-500/30';
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white">Central Tool Gateway & Integrations</h2>
        <p className="text-xs text-slate-400 mt-1">
          Zero direct agent tool access: every execution enforces schema checks, prompt injection defense, idempotency, RBAC, and Tier 3 HITL gates.
        </p>
      </div>

      {error && (
        <div className="p-3 bg-rose-950/40 border border-rose-800/60 rounded-lg text-rose-300 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4" />
          <span>{error}</span>
        </div>
      )}

      {/* Test Console */}
      <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 space-y-3">
        <h3 className="text-sm font-semibold text-white flex items-center gap-2">
          <Wrench className="w-4 h-4 text-teal-400" /> Test Tool Gateway Execution
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <select
            value={selectedTool}
            onChange={(e) => setSelectedTool(e.target.value)}
            className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs font-mono text-slate-100"
          >
            {tools.map((t) => (
              <option key={t.id} value={t.name}>{t.name} ({t.tier})</option>
            ))}
          </select>
          <input
            value={paramsJson}
            onChange={(e) => setParamsJson(e.target.value)}
            className="md:col-span-2 bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs font-mono text-slate-100"
          />
        </div>
        <button
          onClick={() => runMutation.mutate()}
          className="px-4 py-1.5 rounded-lg bg-teal-500 hover:bg-teal-400 text-slate-950 font-semibold text-xs flex items-center gap-1.5"
        >
          <Play className="w-3.5 h-3.5" /> Route Through Tool Gateway
        </button>
        {execResult && (
          <pre className="bg-slate-950 border border-slate-800 rounded-lg p-3 text-xs font-mono text-emerald-300 overflow-x-auto">
            {execResult}
          </pre>
        )}
      </div>

      {/* Tool Catalog */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
        {tools.map((t) => (
          <div key={t.id} className="bg-slate-900/40 border border-slate-800 rounded-xl p-4 space-y-2">
            <div className="flex items-start justify-between gap-2">
              <span className="text-xs font-bold text-white font-mono">{t.name}</span>
              <span className={`text-[10px] font-mono px-1.5 py-0.5 rounded border shrink-0 ${tierColor(t.tier)}`}>
                {t.tier.replace('_', ' ')}
              </span>
            </div>
            <p className="text-[11px] text-slate-400">{t.description}</p>
            <div className="text-[10px] font-mono text-slate-500">
              Required: {(t.input_schema.required || []).join(', ') || 'none'}
            </div>
          </div>
        ))}
      </div>

      {/* Integrations */}
      <div className="space-y-3">
        <h3 className="text-sm font-semibold text-white flex items-center gap-2">
          <Plug className="w-4 h-4 text-teal-400" /> External Integration Adapters (Fernet-Encrypted Credentials)
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {integrations.map((c) => (
            <div key={c.id} className="bg-slate-900/40 border border-slate-800 rounded-xl p-4 space-y-2">
              <div className="flex items-center justify-between">
                <div>
                  <span className="text-xs font-semibold text-white">{c.display_name}</span>
                  <span className="ml-2 text-[10px] font-mono text-slate-500">{c.category}</span>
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
                  placeholder="Enter API key / token (encrypted at rest)"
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

      {/* Recent Executions */}
      {executions.length > 0 && (
        <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-4 space-y-2 overflow-x-auto">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">Recent Tool Executions</h3>
          <table className="w-full text-left text-xs">
            <thead className="text-slate-500 font-mono text-[10px] border-b border-slate-800">
              <tr>
                <th className="py-2">Tool</th>
                <th>Tier</th>
                <th>Actor</th>
                <th>Status</th>
                <th>Duration</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {executions.slice(0, 15).map((e) => (
                <tr key={e.id}>
                  <td className="py-2 font-mono text-slate-200">{e.tool_name}</td>
                  <td className="font-mono text-[10px] text-slate-400">{e.execution_tier}</td>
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
