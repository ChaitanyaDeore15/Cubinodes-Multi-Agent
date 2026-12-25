import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { APIClient } from '../../api/client';
import { AnalyticsOverview, Tenant, User } from '../../types';
import { useAuthStore } from '../../stores/authStore';
import { CreditCard, Users, Cpu, AlertCircle } from 'lucide-react';

export const SettingsPage: React.FC = () => {
  const { isAuthenticated, tenant, user, accessToken, setAuth } = useAuthStore();
  const qc = useQueryClient();
  const [memberEmail, setMemberEmail] = useState('');
  const [memberName, setMemberName] = useState('');
  const [memberPassword, setMemberPassword] = useState('');
  const [memberRole, setMemberRole] = useState('AGENT_OPERATOR');
  const [error, setError] = useState<string | null>(null);

  const { data: overview } = useQuery<AnalyticsOverview>({
    queryKey: ['analytics-overview'],
    queryFn: () => APIClient.get<AnalyticsOverview>('/analytics/overview'),
    enabled: isAuthenticated,
  });

  const { data: members = [] } = useQuery<User[]>({
    queryKey: ['tenant-users'],
    queryFn: () => APIClient.get<User[]>('/tenants/current/users'),
    enabled: isAuthenticated,
  });

  const { data: providerStatus } = useQuery<{
    default_provider: string;
    default_model: string;
    providers: Record<string, { configured: boolean; default_model?: string }>;
  }>({
    queryKey: ['llm-providers'],
    queryFn: () => APIClient.get('/agents/providers/status'),
    enabled: isAuthenticated,
  });

  const tierMutation = useMutation({
    mutationFn: (tier: string) => APIClient.patch<Tenant>('/tenants/current/tier', { tier }),
    onSuccess: (updatedTenant) => {
      if (user && accessToken) setAuth(user, updatedTenant, accessToken);
      qc.invalidateQueries({ queryKey: ['analytics-overview'] });
    },
    onError: (err: Error) => setError(err.message),
  });

  const addMemberMutation = useMutation({
    mutationFn: () =>
      APIClient.post('/tenants/current/users', {
        email: memberEmail,
        full_name: memberName,
        password: memberPassword,
        role: memberRole,
      }),
    onSuccess: () => {
      setMemberEmail('');
      setMemberName('');
      setMemberPassword('');
      setError(null);
      qc.invalidateQueries({ queryKey: ['tenant-users'] });
    },
    onError: (err: Error) => setError(err.message),
  });

  if (!isAuthenticated) {
    return (
      <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-8 text-center text-sm text-slate-400">
        Sign in to manage tenant settings, SaaS subscription quotas, and team RBAC roles.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white">Tenant Settings, Subscription & RBAC</h2>
        <p className="text-xs text-slate-400 mt-1">
          Organization: <strong className="text-slate-200">{tenant?.name}</strong> ({tenant?.slug})
        </p>
      </div>

      {error && (
        <div className="p-3 bg-rose-950/40 border border-rose-800/60 rounded-lg text-rose-300 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4" />
          <span>{error}</span>
        </div>
      )}

      {/* LLM Providers */}
      {providerStatus && (
        <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-5 space-y-3">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <Cpu className="w-4 h-4 text-teal-400" /> LLM Provider Abstraction Status
          </h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            {Object.entries(providerStatus.providers).map(([name, info]) => (
              <div key={name} className="bg-slate-950 border border-slate-800 rounded-lg p-3">
                <div className="text-xs font-mono text-white uppercase">{name}</div>
                <div className={`text-[11px] mt-1 font-semibold ${info.configured ? 'text-emerald-400' : 'text-slate-500'}`}>
                  {info.configured ? 'Configured' : 'Not Configured'}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* SaaS Subscription & Quotas */}
      {overview && (
        <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <CreditCard className="w-4 h-4 text-teal-400" /> Subscription Tier & Monthly Quotas ({overview.subscription.period})
            </h3>
            <div className="flex gap-2">
              {['STARTER', 'PRO', 'ENTERPRISE'].map((t) => (
                <button
                  key={t}
                  onClick={() => tierMutation.mutate(t)}
                  className={`px-3 py-1 rounded-lg text-xs font-mono border transition ${
                    overview.subscription.tier === t
                      ? 'bg-teal-500 text-slate-950 border-teal-400 font-bold'
                      : 'bg-slate-950 text-slate-300 border-slate-700 hover:border-teal-500'
                  }`}
                >
                  {t}
                </button>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
            {[
              { label: 'Tasks', val: overview.subscription.usage.tasks_count, max: Number(overview.subscription.limits.max_tasks_per_month) },
              { label: 'Tokens', val: overview.subscription.usage.tokens_used, max: Number(overview.subscription.limits.max_tokens_per_month) },
              { label: 'Tool Executions', val: overview.subscription.usage.tool_executions_count, max: Number(overview.subscription.limits.max_tool_executions_per_month) },
            ].map((q) => {
              const pct = Math.min(100, Math.round((q.val / Math.max(1, q.max)) * 100));
              return (
                <div key={q.label} className="bg-slate-950 border border-slate-800 rounded-lg p-3 space-y-2">
                  <div className="flex justify-between font-mono">
                    <span className="text-slate-300">{q.label}</span>
                    <span className="text-teal-300">{q.val} / {q.max.toLocaleString()}</span>
                  </div>
                  <div className="h-1.5 bg-slate-800 rounded-full overflow-hidden">
                    <div className="h-full bg-teal-500" style={{ width: `${pct}%` }} />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Team RBAC */}
      <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-5 space-y-4">
        <h3 className="text-sm font-semibold text-white flex items-center gap-2">
          <Users className="w-4 h-4 text-teal-400" /> Team Members & RBAC Roles
        </h3>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            addMemberMutation.mutate();
          }}
          className="grid grid-cols-1 md:grid-cols-5 gap-2"
        >
          <input required placeholder="Full Name" value={memberName} onChange={(e) => setMemberName(e.target.value)} className="bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1.5 text-xs text-slate-100" />
          <input required type="email" placeholder="Email" value={memberEmail} onChange={(e) => setMemberEmail(e.target.value)} className="bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1.5 text-xs text-slate-100" />
          <input required type="password" placeholder="Temp Password (8+)" value={memberPassword} onChange={(e) => setMemberPassword(e.target.value)} className="bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1.5 text-xs text-slate-100" />
          <select value={memberRole} onChange={(e) => setMemberRole(e.target.value)} className="bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1.5 text-xs text-slate-100">
            <option value="TENANT_ADMIN">TENANT_ADMIN</option>
            <option value="DEPT_HEAD">DEPT_HEAD</option>
            <option value="AGENT_OPERATOR">AGENT_OPERATOR</option>
            <option value="AUDITOR">AUDITOR</option>
            <option value="VIEWER">VIEWER</option>
          </select>
          <button type="submit" className="px-3 py-1.5 rounded-lg bg-teal-500 text-slate-950 font-semibold text-xs">
            Invite Member
          </button>
        </form>

        <div className="divide-y divide-slate-800/60 text-xs">
          {members.map((m) => (
            <div key={m.id} className="py-2 flex items-center justify-between">
              <div>
                <span className="font-semibold text-slate-100">{m.full_name}</span>
                <span className="ml-2 text-slate-400">{m.email}</span>
              </div>
              <span className="font-mono text-[10px] px-2 py-0.5 rounded bg-slate-800 text-teal-300 border border-slate-700">
                {m.role}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
