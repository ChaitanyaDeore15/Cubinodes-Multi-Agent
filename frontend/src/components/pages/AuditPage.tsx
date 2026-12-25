import React, { useState } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { APIClient } from '../../api/client';
import { AuditLogEntry } from '../../types';
import { useAuthStore } from '../../stores/authStore';
import { ShieldCheck, AlertCircle, CheckCircle2 } from 'lucide-react';

export const AuditPage: React.FC = () => {
  const { isAuthenticated } = useAuthStore();
  const [verifyResult, setVerifyResult] = useState<{ valid: boolean; entries_checked: number; reason?: string } | null>(null);

  const { data: logs = [], isLoading, error } = useQuery<AuditLogEntry[]>({
    queryKey: ['audit-logs'],
    queryFn: () => APIClient.get<AuditLogEntry[]>('/audit?limit=100'),
    enabled: isAuthenticated,
  });

  const verifyMutation = useMutation({
    mutationFn: () => APIClient.get<{ valid: boolean; entries_checked: number; reason?: string }>('/audit/verify'),
    onSuccess: (res) => setVerifyResult(res),
  });

  if (!isAuthenticated) {
    return (
      <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-8 text-center text-sm text-slate-400">
        Sign in with Admin or Auditor permissions to inspect the immutable audit trail.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white">Tamper-Evident Audit Trail</h2>
          <p className="text-xs text-slate-400 mt-1">
            SHA-256 hash-chained log capturing authentication, agent revisions, tool calls, and human approvals.
          </p>
        </div>
        <button
          onClick={() => verifyMutation.mutate()}
          className="px-4 py-2 rounded-lg bg-teal-500 hover:bg-teal-400 text-slate-950 font-semibold text-xs flex items-center gap-1.5"
        >
          <ShieldCheck className="w-4 h-4" /> Verify Hash Chain Integrity
        </button>
      </div>

      {verifyResult && (
        <div
          className={`p-3 rounded-lg border text-xs flex items-center gap-2 ${
            verifyResult.valid
              ? 'bg-emerald-950/40 border-emerald-800/60 text-emerald-300'
              : 'bg-rose-950/40 border-rose-800/60 text-rose-300'
          }`}
        >
          <CheckCircle2 className="w-4 h-4" />
          <span>
            Chain integrity: <strong>{verifyResult.valid ? 'VALID' : 'BROKEN'}</strong> — {verifyResult.entries_checked} entries verified.
          </span>
        </div>
      )}

      {error && (
        <div className="p-3 bg-rose-950/40 border border-rose-800/60 rounded-lg text-rose-300 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4" />
          <span>{(error as Error).message}</span>
        </div>
      )}

      {isLoading ? (
        <div className="text-xs text-slate-400">Loading audit logs...</div>
      ) : (
        <div className="bg-slate-900/40 border border-slate-800 rounded-xl overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-950/70 text-slate-400 font-mono text-[10px] border-b border-slate-800">
              <tr>
                <th className="p-3">Time</th>
                <th className="p-3">Action</th>
                <th className="p-3">Actor</th>
                <th className="p-3">Target</th>
                <th className="p-3">Entry Hash</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {logs.map((l) => (
                <tr key={l.id} className="hover:bg-slate-800/30">
                  <td className="p-3 font-mono text-[10px] text-slate-400 whitespace-nowrap">
                    {new Date(l.created_at).toLocaleString()}
                  </td>
                  <td className="p-3 font-mono text-teal-300">{l.action}</td>
                  <td className="p-3 text-slate-300">{l.actor_name || l.actor_type}</td>
                  <td className="p-3 font-mono text-[10px] text-slate-400">{l.target_entity || '-'}</td>
                  <td className="p-3 font-mono text-[10px] text-slate-500">
                    {l.entry_hash ? `${l.entry_hash.slice(0, 14)}…` : '-'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
