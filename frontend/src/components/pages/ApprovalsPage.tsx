import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { APIClient } from '../../api/client';
import { ApprovalTicket } from '../../types';
import { useAuthStore } from '../../stores/authStore';
import { ShieldAlert, CheckCircle2, XCircle, Clock, AlertCircle, Hash } from 'lucide-react';

export const ApprovalsPage: React.FC = () => {
  const { isAuthenticated } = useAuthStore();
  const qc = useQueryClient();
  const [filter, setFilter] = useState('PENDING');
  const [reasons, setReasons] = useState<Record<string, string>>({});
  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const { data: tickets = [], isLoading } = useQuery<ApprovalTicket[]>({
    queryKey: ['approvals', filter],
    queryFn: () => APIClient.get<ApprovalTicket[]>(`/approvals${filter ? `?status=${filter}` : ''}`),
    enabled: isAuthenticated,
    refetchInterval: 8000,
  });

  const decideMutation = useMutation({
    mutationFn: ({ id, decision, reason }: { id: string; decision: string; reason: string }) =>
      APIClient.post<{ ticket: ApprovalTicket; execution_status?: string; execution_error?: string }>(
        `/approvals/${id}/decision`,
        { decision, reason }
      ),
    onSuccess: (res) => {
      setError(null);
      setFeedback(
        `Ticket ${res.ticket.status}. Tool execution status: ${res.execution_status || 'N/A'}${
          res.execution_error ? ` — ${res.execution_error}` : ''
        }`
      );
      qc.invalidateQueries({ queryKey: ['approvals'] });
      qc.invalidateQueries({ queryKey: ['tasks'] });
      qc.invalidateQueries({ queryKey: ['analytics-overview'] });
    },
    onError: (err: Error) => setError(err.message),
  });

  if (!isAuthenticated) {
    return (
      <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-8 text-center text-sm text-slate-400">
        Sign in to review and authorize Tier 3 consequential actions.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white">Human-in-the-Loop Governance Queue</h2>
          <p className="text-xs text-slate-400 mt-1">
            All Tier 3 external consequential actions halt until explicitly signed off with SHA-256 payload verification.
          </p>
        </div>
        <select
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-slate-200"
        >
          <option value="PENDING">Pending Only</option>
          <option value="">All Tickets</option>
          <option value="APPROVED">Approved</option>
          <option value="REJECTED">Rejected</option>
          <option value="EXPIRED">Expired</option>
        </select>
      </div>

      {feedback && (
        <div className="p-3 bg-emerald-950/40 border border-emerald-800/60 rounded-lg text-emerald-300 text-xs">
          {feedback}
        </div>
      )}
      {error && (
        <div className="p-3 bg-rose-950/40 border border-rose-800/60 rounded-lg text-rose-300 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4" />
          <span>{error}</span>
        </div>
      )}

      {isLoading ? (
        <div className="text-xs text-slate-400">Loading approval queue...</div>
      ) : tickets.length === 0 ? (
        <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-8 text-center text-xs text-slate-400">
          No approval tickets matching filter "{filter || 'ALL'}".
        </div>
      ) : (
        <div className="space-y-4">
          {tickets.map((t) => (
            <div key={t.id} className="bg-slate-900/50 border border-slate-800 rounded-xl p-5 space-y-3">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <ShieldAlert className="w-4 h-4 text-amber-400" />
                    <span className="text-sm font-bold text-white font-mono">{t.action_name}</span>
                    <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-amber-500/15 text-amber-300 border border-amber-500/30">
                      {t.tier}
                    </span>
                  </div>
                  <p className="text-xs text-slate-400">{t.reason_summary}</p>
                </div>
                <span className="text-xs font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-200 border border-slate-700">
                  {t.status}
                </span>
              </div>

              <div className="bg-slate-950 border border-slate-800 rounded-lg p-3 space-y-2">
                <div className="text-[10px] font-mono text-slate-500 flex items-center gap-1.5">
                  <Hash className="w-3 h-3" /> Payload Hash: {t.payload_hash}
                </div>
                <pre className="text-xs font-mono text-teal-300 overflow-x-auto">
                  {JSON.stringify(t.action_payload, null, 2)}
                </pre>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3 text-[11px] text-slate-400">
                <div className="flex items-center gap-3 font-mono">
                  <span className="flex items-center gap-1">
                    <Clock className="w-3 h-3" /> Expires: {new Date(t.expires_at).toLocaleString()}
                  </span>
                  <span>Required roles: {t.required_roles.join(', ')}</span>
                </div>
              </div>

              {t.status === 'PENDING' ? (
                <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-slate-800/60">
                  <input
                    value={reasons[t.id] || ''}
                    onChange={(e) => setReasons({ ...reasons, [t.id]: e.target.value })}
                    placeholder="Decision rationale (recorded in immutable audit chain)..."
                    className="flex-1 min-w-[240px] bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-xs text-slate-100"
                  />
                  <button
                    onClick={() => decideMutation.mutate({ id: t.id, decision: 'APPROVED', reason: reasons[t.id] || 'Approved by operator' })}
                    disabled={decideMutation.isPending}
                    className="px-3.5 py-1.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-semibold text-xs flex items-center gap-1"
                  >
                    <CheckCircle2 className="w-3.5 h-3.5" /> Approve
                  </button>
                  <button
                    onClick={() => decideMutation.mutate({ id: t.id, decision: 'REJECTED', reason: reasons[t.id] || 'Rejected by operator' })}
                    disabled={decideMutation.isPending}
                    className="px-3.5 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-500 text-white font-semibold text-xs flex items-center gap-1"
                  >
                    <XCircle className="w-3.5 h-3.5" /> Reject
                  </button>
                </div>
              ) : (
                t.decision_reason && (
                  <div className="text-xs text-slate-400 border-t border-slate-800/60 pt-2">
                    Decision reason: <span className="text-slate-200">{t.decision_reason}</span>
                  </div>
                )
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
