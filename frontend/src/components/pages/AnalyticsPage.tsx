import React from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { APIClient } from '../../api/client';
import { AgentEvaluation, AnalyticsOverview } from '../../types';
import { useAuthStore } from '../../stores/authStore';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import { FlaskConical, CheckCircle2, XCircle } from 'lucide-react';

const COLORS = ['#14b8a6', '#38bdf8', '#f59e0b', '#f43f5e', '#a78bfa'];

export const AnalyticsPage: React.FC = () => {
  const { isAuthenticated } = useAuthStore();
  const qc = useQueryClient();

  const { data: overview } = useQuery<AnalyticsOverview>({
    queryKey: ['analytics-overview'],
    queryFn: () => APIClient.get<AnalyticsOverview>('/analytics/overview'),
    enabled: isAuthenticated,
  });

  const { data: evals = [] } = useQuery<AgentEvaluation[]>({
    queryKey: ['evaluations'],
    queryFn: () => APIClient.get<AgentEvaluation[]>('/analytics/evaluations'),
    enabled: isAuthenticated,
  });

  const runEvalMutation = useMutation({
    mutationFn: () => APIClient.post('/analytics/evaluations/run', {}),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['evaluations'] });
      qc.invalidateQueries({ queryKey: ['analytics-overview'] });
    },
  });

  if (!isAuthenticated) {
    return (
      <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-8 text-center text-sm text-slate-400">
        Sign in to inspect analytics, cost tracking, and agent evaluations.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white">Analytics, Monitoring & Agent Evaluations</h2>
          <p className="text-xs text-slate-400 mt-1">
            Real-time token cost accounting, tool tier governance metrics, and automated safety/routing evaluation suites.
          </p>
        </div>
        <button
          onClick={() => runEvalMutation.mutate()}
          disabled={runEvalMutation.isPending}
          className="px-4 py-2 rounded-lg bg-teal-500 hover:bg-teal-400 text-slate-950 font-semibold text-xs flex items-center gap-1.5"
        >
          <FlaskConical className="w-3.5 h-3.5" />
          {runEvalMutation.isPending ? 'Running Suite...' : 'Run Evaluation Suite'}
        </button>
      </div>

      {overview && (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-4">
              <div className="text-[11px] text-slate-400">Total Tasks</div>
              <div className="text-2xl font-bold text-white mt-1">{overview.summary.total_tasks}</div>
            </div>
            <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-4">
              <div className="text-[11px] text-slate-400">Avg Latency</div>
              <div className="text-2xl font-bold text-teal-400 mt-1">{overview.summary.avg_task_duration_ms}ms</div>
            </div>
            <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-4">
              <div className="text-[11px] text-slate-400">Eval Score Avg</div>
              <div className="text-2xl font-bold text-emerald-400 mt-1">{overview.summary.eval_avg_score_pct}%</div>
            </div>
            <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-4">
              <div className="text-[11px] text-slate-400">Est. LLM Cost</div>
              <div className="text-2xl font-bold text-amber-400 mt-1">
                ${overview.subscription.usage.estimated_cost_usd.toFixed(4)}
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-5">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-4">
                Token Usage by Department
              </h3>
              <div className="h-56">
                {overview.usage_by_department.length === 0 ? (
                  <div className="h-full flex items-center justify-center text-xs text-slate-500">
                    Run tasks to populate LLM token analytics.
                  </div>
                ) : (
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={overview.usage_by_department}>
                      <XAxis dataKey="department" stroke="#94a3b8" fontSize={10} />
                      <YAxis stroke="#94a3b8" fontSize={10} />
                      <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', fontSize: 12 }} />
                      <Bar dataKey="tokens" fill="#14b8a6" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                )}
              </div>
            </div>

            <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-5">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-4">
                Tool Executions by Governance Tier
              </h3>
              <div className="h-56">
                {overview.tools_by_tier.length === 0 ? (
                  <div className="h-full flex items-center justify-center text-xs text-slate-500">
                    Execute tools through the Tool Gateway to view tier distribution.
                  </div>
                ) : (
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie data={overview.tools_by_tier} dataKey="value" nameKey="name" outerRadius={80} label>
                        {overview.tools_by_tier.map((_, idx) => (
                          <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', fontSize: 12 }} />
                    </PieChart>
                  </ResponsiveContainer>
                )}
              </div>
            </div>
          </div>
        </>
      )}

      <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-5 space-y-3">
        <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
          Agent Evaluation Results ({evals.length})
        </h3>
        {evals.length === 0 ? (
          <div className="text-xs text-slate-500">Click "Run Evaluation Suite" above to benchmark safety & routing.</div>
        ) : (
          <div className="space-y-2">
            {evals.slice(0, 10).map((e) => (
              <div key={e.id} className="bg-slate-950 border border-slate-800 rounded-lg p-3 text-xs space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-white flex items-center gap-1.5">
                    {e.passed ? (
                      <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                    ) : (
                      <XCircle className="w-4 h-4 text-rose-400" />
                    )}
                    [{e.eval_suite}] {e.task_prompt}
                  </span>
                  <span className="font-mono text-teal-300">{Math.round(e.overall_score * 100)}%</span>
                </div>
                <div className="text-[11px] text-slate-400 font-mono">{e.actual_output}</div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
