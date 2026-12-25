import React, { useEffect, useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { APIClient } from '../../api/client';
import { Department, TaskRecord } from '../../types';
import { useAuthStore } from '../../stores/authStore';
import { Play, Radio, MessageSquare, FileText, AlertCircle, ShieldAlert, CheckCircle2, Clock } from 'lucide-react';

export const TasksPage: React.FC<{ onNavigateApprovals?: () => void }> = ({ onNavigateApprovals }) => {
  const { isAuthenticated, accessToken } = useAuthStore();
  const qc = useQueryClient();
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [priority, setPriority] = useState('HIGH');
  const [departmentId, setDepartmentId] = useState('');
  const [selectedTaskId, setSelectedTaskId] = useState<string | null>(null);
  const [wsEvents, setWsEvents] = useState<{ type: string; payload: Record<string, unknown>; timestamp: string }[]>([]);
  const [error, setError] = useState<string | null>(null);

  const { data: departments = [] } = useQuery<Department[]>({
    queryKey: ['departments'],
    queryFn: () => APIClient.get<Department[]>('/departments'),
    enabled: isAuthenticated,
  });

  const { data: tasks = [] } = useQuery<TaskRecord[]>({
    queryKey: ['tasks'],
    queryFn: () => APIClient.get<TaskRecord[]>('/tasks'),
    enabled: isAuthenticated,
    refetchInterval: 8000,
  });

  const { data: taskDetail } = useQuery<TaskRecord>({
    queryKey: ['task-detail', selectedTaskId],
    queryFn: () => APIClient.get<TaskRecord>(`/tasks/${selectedTaskId}`),
    enabled: !!selectedTaskId && isAuthenticated,
  });

  useEffect(() => {
    if (!isAuthenticated || !accessToken) return;
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const ws = new WebSocket(`${protocol}//${window.location.host}/ws/tenant?token=${encodeURIComponent(accessToken)}`);
    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data);
        setWsEvents((prev) => [msg, ...prev].slice(0, 20));
        qc.invalidateQueries({ queryKey: ['tasks'] });
        qc.invalidateQueries({ queryKey: ['approvals'] });
      } catch {
        // ignore malformed frames
      }
    };
    return () => ws.close();
  }, [isAuthenticated, accessToken, qc]);

  const submitMutation = useMutation({
    mutationFn: () =>
      APIClient.post<TaskRecord>('/tasks', {
        title,
        description,
        priority,
        department_id: departmentId || null,
      }),
    onSuccess: (created) => {
      setTitle('');
      setDescription('');
      setError(null);
      setSelectedTaskId(created.id);
      qc.invalidateQueries({ queryKey: ['tasks'] });
      qc.invalidateQueries({ queryKey: ['approvals'] });
      qc.invalidateQueries({ queryKey: ['analytics-overview'] });
    },
    onError: (err: Error) => setError(err.message),
  });

  if (!isAuthenticated) {
    return (
      <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-8 text-center text-sm text-slate-400">
        Sign in to submit initiatives to the Master Business Orchestrator.
      </div>
    );
  }

  const badgeForStatus = (status: string) => {
    if (status === 'COMPLETED') return 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30';
    if (status === 'WAITING_APPROVAL') return 'bg-amber-500/15 text-amber-300 border-amber-500/30';
    if (status === 'FAILED' || status === 'CANCELLED') return 'bg-rose-500/15 text-rose-300 border-rose-500/30';
    return 'bg-slate-800 text-slate-300 border-slate-700';
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white">Task Orchestrator & Workflows</h2>
          <p className="text-xs text-slate-400 mt-1">
            LangGraph Master Orchestrator coordinates Department Supervisors, shared memory, Tool Gateway, and HITL pauses.
          </p>
        </div>
        <span className="flex items-center gap-1.5 text-[11px] font-mono text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 px-2.5 py-1 rounded-full">
          <Radio className="w-3 h-3 animate-pulse" /> Live WebSocket Stream
        </span>
      </div>

      {error && (
        <div className="p-3 bg-rose-950/40 border border-rose-800/60 rounded-lg text-rose-300 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4" />
          <span>{error}</span>
        </div>
      )}

      <form
        onSubmit={(e) => {
          e.preventDefault();
          submitMutation.mutate();
        }}
        className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 space-y-3"
      >
        <h3 className="text-sm font-semibold text-white">Submit Executive Business Initiative</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <input
            required
            placeholder="Initiative title (e.g. Launch Q3 SaaS campaign)"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="md:col-span-1 bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs text-slate-100"
          />
          <select
            value={departmentId}
            onChange={(e) => setDepartmentId(e.target.value)}
            className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs text-slate-100"
          >
            <option value="">Auto-route via Master Orchestrator</option>
            {departments.map((d) => (
              <option key={d.id} value={d.id}>{d.name} ({d.code})</option>
            ))}
          </select>
          <select
            value={priority}
            onChange={(e) => setPriority(e.target.value)}
            className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs text-slate-100"
          >
            <option value="LOW">Priority: LOW</option>
            <option value="MEDIUM">Priority: MEDIUM</option>
            <option value="HIGH">Priority: HIGH</option>
            <option value="CRITICAL">Priority: CRITICAL</option>
          </select>
        </div>
        <textarea
          required
          rows={2}
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="Describe objective, constraints, or external actions (e.g. 'Prepare budget forecast and send email to vendor' will trigger a Tier 3 approval gate)..."
          className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs text-slate-100"
        />
        <button
          type="submit"
          disabled={submitMutation.isPending}
          className="px-4 py-2 rounded-lg bg-teal-500 hover:bg-teal-400 disabled:opacity-50 text-slate-950 font-semibold text-xs flex items-center gap-1.5"
        >
          <Play className="w-3.5 h-3.5" />
          {submitMutation.isPending ? 'Orchestrating Multi-Agent Run...' : 'Execute Initiative'}
        </button>
      </form>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Task List */}
        <div className="space-y-2 lg:col-span-1">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">Recent Tasks ({tasks.length})</h3>
          <div className="space-y-2 max-h-[520px] overflow-y-auto pr-1">
            {tasks.length === 0 ? (
              <div className="text-xs text-slate-500 bg-slate-900/40 border border-slate-800 rounded-xl p-4">
                No tasks executed yet. Submit an initiative above.
              </div>
            ) : (
              tasks.map((t) => (
                <button
                  key={t.id}
                  onClick={() => setSelectedTaskId(t.id)}
                  className={`w-full text-left p-3.5 rounded-xl border transition ${
                    selectedTaskId === t.id
                      ? 'bg-teal-500/10 border-teal-500/40'
                      : 'bg-slate-900/40 border-slate-800 hover:border-slate-700'
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <span className="text-xs font-semibold text-white line-clamp-1">{t.title}</span>
                    <span className={`text-[10px] font-mono px-1.5 py-0.5 rounded border shrink-0 ${badgeForStatus(t.status)}`}>
                      {t.status}
                    </span>
                  </div>
                  <div className="flex items-center gap-3 mt-2 text-[10px] text-slate-400 font-mono">
                    <span className="flex items-center gap-1"><Clock className="w-3 h-3" /> {t.duration_ms}ms</span>
                    <span>{t.total_tokens} tok</span>
                    <span>${t.estimated_cost_usd.toFixed(4)}</span>
                  </div>
                </button>
              ))
            )}
          </div>
        </div>

        {/* Task Trace Detail */}
        <div className="lg:col-span-2 bg-slate-900/40 border border-slate-800 rounded-xl p-5 space-y-5">
          {!taskDetail ? (
            <div className="text-xs text-slate-400 text-center py-12">
              Select a task to inspect its LangGraph steps, artifacts, and inter-agent messages.
            </div>
          ) : (
            <>
              <div className="flex flex-wrap items-start justify-between gap-2 border-b border-slate-800 pb-3">
                <div>
                  <h3 className="text-base font-bold text-white">{taskDetail.title}</h3>
                  <p className="text-xs text-slate-400 mt-0.5">{taskDetail.description}</p>
                </div>
                <div className="flex items-center gap-2">
                  <span className={`text-[11px] font-mono px-2 py-0.5 rounded border ${badgeForStatus(taskDetail.status)}`}>
                    {taskDetail.status}
                  </span>
                  {taskDetail.status === 'WAITING_APPROVAL' && onNavigateApprovals && (
                    <button
                      onClick={onNavigateApprovals}
                      className="text-xs px-2.5 py-1 rounded bg-amber-500 text-slate-950 font-semibold flex items-center gap-1"
                    >
                      <ShieldAlert className="w-3.5 h-3.5" /> Review Approval
                    </button>
                  )}
                </div>
              </div>

              <div className="space-y-2">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400">Execution Trace</h4>
                <div className="space-y-2 max-h-64 overflow-y-auto">
                  {(taskDetail.steps || []).map((s) => (
                    <div key={s.id} className="bg-slate-950 border border-slate-800 rounded-lg p-3 text-xs space-y-1">
                      <div className="flex items-center justify-between font-mono text-[10px]">
                        <span className="text-teal-400 font-semibold">
                          #{s.step_number} {s.agent_name} [{s.step_type}]
                        </span>
                        <span className="text-slate-500">{s.status}</span>
                      </div>
                      <p className="text-slate-300 whitespace-pre-wrap leading-relaxed">{s.thought_process}</p>
                    </div>
                  ))}
                </div>
              </div>

              {(taskDetail.messages || []).length > 0 && (
                <div className="space-y-2">
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                    <MessageSquare className="w-3.5 h-3.5" /> Inter-Agent Communication
                  </h4>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                    {taskDetail.messages!.map((m) => (
                      <div key={m.id} className="bg-slate-950/70 border border-slate-800/80 rounded-lg p-2.5 text-[11px]">
                        <div className="font-mono text-emerald-400">
                          {m.from_agent_name} → {m.to_agent_name}
                        </div>
                        <div className="text-slate-500 text-[10px]">{m.message_type}</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {(taskDetail.artifacts || []).length > 0 && (
                <div className="space-y-2">
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                    <FileText className="w-3.5 h-3.5" /> Artifacts
                  </h4>
                  {taskDetail.artifacts!.map((a) => (
                    <div key={a.id} className="bg-slate-950 border border-slate-800 rounded-lg p-3 text-xs space-y-1">
                      <div className="font-semibold text-teal-300 flex items-center gap-1.5">
                        <CheckCircle2 className="w-3.5 h-3.5" /> {a.title}
                      </div>
                      <pre className="text-slate-300 whitespace-pre-wrap font-sans text-xs max-h-48 overflow-y-auto">
                        {a.content}
                      </pre>
                    </div>
                  ))}
                </div>
              )}
            </>
          )}
        </div>
      </div>

      {wsEvents.length > 0 && (
        <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-4 space-y-2">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400">Live WebSocket Event Feed</h4>
          <div className="space-y-1 max-h-32 overflow-y-auto font-mono text-[11px]">
            {wsEvents.map((ev, i) => (
              <div key={i} className="text-slate-400">
                <span className="text-teal-400">[{ev.type}]</span> {JSON.stringify(ev.payload).slice(0, 140)}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
