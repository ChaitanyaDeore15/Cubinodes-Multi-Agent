import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { APIClient } from '../../api/client';
import { AgentDefinition, AgentVersion } from '../../types';
import { useAuthStore } from '../../stores/authStore';
import { Bot, Plus, History, RotateCcw, AlertCircle, X } from 'lucide-react';

export const AgentsPage: React.FC = () => {
  const { isAuthenticated } = useAuthStore();
  const qc = useQueryClient();
  const [roleFilter, setRoleFilter] = useState('');
  const [showCreate, setShowCreate] = useState(false);
  const [selectedAgent, setSelectedAgent] = useState<AgentDefinition | null>(null);
  const [newPrompt, setNewPrompt] = useState('');
  const [changeNote, setChangeNote] = useState('');
  const [error, setError] = useState<string | null>(null);

  // Create form state
  const [form, setForm] = useState({
    name: '',
    role_type: 'SPECIALIST',
    department_code: 'STRATEGY',
    system_prompt: 'You are a specialized business agent operating under AIBOS governance policies.',
    model_provider: 'groq',
    model_name: 'qwen/qwen3.8-27b',
    tools_allowed: 'search_business_memory,create_internal_note',
  });

  const { data: agents = [], isLoading } = useQuery<AgentDefinition[]>({
    queryKey: ['agents', roleFilter],
    queryFn: () => APIClient.get<AgentDefinition[]>(`/agents${roleFilter ? `?role_type=${roleFilter}` : ''}`),
    enabled: isAuthenticated,
  });

  const { data: versions = [] } = useQuery<AgentVersion[]>({
    queryKey: ['agent-versions', selectedAgent?.id],
    queryFn: () => APIClient.get<AgentVersion[]>(`/agents/${selectedAgent!.id}/versions`),
    enabled: !!selectedAgent,
  });

  const createMutation = useMutation({
    mutationFn: () =>
      APIClient.post('/agents', {
        ...form,
        tools_allowed: form.tools_allowed.split(',').map((s) => s.trim()).filter(Boolean),
      }),
    onSuccess: () => {
      setShowCreate(false);
      setError(null);
      qc.invalidateQueries({ queryKey: ['agents'] });
    },
    onError: (err: Error) => setError(err.message),
  });

  const updateMutation = useMutation({
    mutationFn: () =>
      APIClient.patch<AgentDefinition>(`/agents/${selectedAgent!.id}`, {
        system_prompt: newPrompt,
        change_note: changeNote || 'Prompt refinement',
      }),
    onSuccess: (updated) => {
      setSelectedAgent(updated);
      setChangeNote('');
      qc.invalidateQueries({ queryKey: ['agents'] });
      qc.invalidateQueries({ queryKey: ['agent-versions', updated.id] });
    },
    onError: (err: Error) => setError(err.message),
  });

  const rollbackMutation = useMutation({
    mutationFn: (version: number) =>
      APIClient.post<AgentDefinition>(`/agents/${selectedAgent!.id}/rollback/${version}`),
    onSuccess: (updated) => {
      setSelectedAgent(updated);
      setNewPrompt(updated.system_prompt);
      qc.invalidateQueries({ queryKey: ['agents'] });
      qc.invalidateQueries({ queryKey: ['agent-versions', updated.id] });
    },
    onError: (err: Error) => setError(err.message),
  });

  if (!isAuthenticated) {
    return (
      <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-8 text-center text-sm text-slate-400">
        Sign in to view and configure your multi-agent workforce.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-white">Agent Registry & Versioning</h2>
          <p className="text-xs text-slate-400 mt-1">
            Configurable Master Orchestrator, 9 Department Supervisors, and dynamic Specialist Agents with full revision history.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={roleFilter}
            onChange={(e) => setRoleFilter(e.target.value)}
            className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-slate-200"
          >
            <option value="">All Roles</option>
            <option value="MASTER">Master</option>
            <option value="SUPERVISOR">Supervisors</option>
            <option value="SPECIALIST">Specialists</option>
          </select>
          <button
            onClick={() => setShowCreate(!showCreate)}
            className="px-3 py-1.5 rounded-lg bg-teal-500 hover:bg-teal-400 text-slate-950 font-semibold text-xs flex items-center gap-1.5"
          >
            <Plus className="w-3.5 h-3.5" /> New Agent
          </button>
        </div>
      </div>

      {error && (
        <div className="p-3 bg-rose-950/40 border border-rose-800/60 rounded-lg text-rose-300 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4" />
          <span>{error}</span>
        </div>
      )}

      {showCreate && (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            createMutation.mutate();
          }}
          className="bg-slate-900/60 border border-teal-500/30 rounded-xl p-5 space-y-3"
        >
          <h3 className="text-sm font-semibold text-white">Register Configurable Agent</h3>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
            <input
              required
              placeholder="Agent Name"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs text-slate-100"
            />
            <select
              value={form.role_type}
              onChange={(e) => setForm({ ...form, role_type: e.target.value })}
              className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs text-slate-100"
            >
              <option value="SPECIALIST">SPECIALIST</option>
              <option value="SUPERVISOR">SUPERVISOR</option>
            </select>
            <input
              placeholder="Department Code (e.g. FINANCE)"
              value={form.department_code}
              onChange={(e) => setForm({ ...form, department_code: e.target.value.toUpperCase() })}
              className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs font-mono text-slate-100"
            />
            <input
              placeholder="Model (e.g. openai/gpt-oss-20b)"
              value={form.model_name}
              onChange={(e) => setForm({ ...form, model_name: e.target.value })}
              className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs font-mono text-slate-100"
            />
          </div>
          <textarea
            rows={2}
            value={form.system_prompt}
            onChange={(e) => setForm({ ...form, system_prompt: e.target.value })}
            placeholder="System prompt"
            className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs text-slate-100"
          />
          <input
            value={form.tools_allowed}
            onChange={(e) => setForm({ ...form, tools_allowed: e.target.value })}
            placeholder="Allowed tools (comma-separated)"
            className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs font-mono text-slate-100"
          />
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setShowCreate(false)} className="px-3 py-1.5 text-xs text-slate-400">
              Cancel
            </button>
            <button type="submit" className="px-4 py-1.5 rounded-lg bg-teal-500 text-slate-950 font-semibold text-xs">
              Create Agent
            </button>
          </div>
        </form>
      )}

      {isLoading ? (
        <div className="text-xs text-slate-400">Loading agent registry...</div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {agents.map((a) => (
            <div key={a.id} className="bg-slate-900/40 border border-slate-800 rounded-xl p-4 flex flex-col justify-between">
              <div className="space-y-2">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Bot className="w-4 h-4 text-teal-400 shrink-0" />
                    <h3 className="text-sm font-semibold text-white">{a.name}</h3>
                  </div>
                  <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-teal-500/10 text-teal-300 border border-teal-500/20">
                    v{a.version}
                  </span>
                </div>
                <div className="flex flex-wrap gap-1.5 text-[10px] font-mono">
                  <span className="px-1.5 py-0.5 rounded bg-slate-800 text-slate-300">{a.role_type}</span>
                  {a.department_code && (
                    <span className="px-1.5 py-0.5 rounded bg-slate-800 text-emerald-300">{a.department_code}</span>
                  )}
                  <span className="px-1.5 py-0.5 rounded bg-slate-800 text-slate-400">{a.model_provider}/{a.model_name}</span>
                </div>
                <p className="text-xs text-slate-400 line-clamp-2">{a.description || a.system_prompt}</p>
                <div className="text-[10px] text-slate-500 font-mono">
                  Tools: {a.tools_allowed.length ? a.tools_allowed.join(', ') : 'none'}
                </div>
              </div>
              <button
                onClick={() => {
                  setSelectedAgent(a);
                  setNewPrompt(a.system_prompt);
                }}
                className="mt-4 pt-3 border-t border-slate-800/60 text-xs text-teal-400 hover:text-teal-300 flex items-center gap-1.5 font-medium"
              >
                <History className="w-3.5 h-3.5" /> Configure & Version History
              </button>
            </div>
          ))}
        </div>
      )}

      {selectedAgent && (
        <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-2xl max-h-[85vh] overflow-y-auto p-6 space-y-5 relative">
            <button
              onClick={() => setSelectedAgent(null)}
              className="absolute top-4 right-4 text-slate-400 hover:text-white"
            >
              <X className="w-5 h-5" />
            </button>
            <div>
              <h3 className="text-lg font-bold text-white">{selectedAgent.name}</h3>
              <p className="text-xs text-slate-400 font-mono">
                Current version: v{selectedAgent.version} • {selectedAgent.role_type}
              </p>
            </div>

            <div className="space-y-2">
              <label className="block text-xs font-medium text-slate-300">System Prompt (saving creates a new immutable version)</label>
              <textarea
                rows={4}
                value={newPrompt}
                onChange={(e) => setNewPrompt(e.target.value)}
                className="w-full bg-slate-950 border border-slate-800 rounded-lg p-3 text-xs text-slate-100 font-mono"
              />
              <div className="flex gap-2">
                <input
                  value={changeNote}
                  onChange={(e) => setChangeNote(e.target.value)}
                  placeholder="Change note (e.g. tightened compliance rules)"
                  className="flex-1 bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-xs text-slate-100"
                />
                <button
                  onClick={() => updateMutation.mutate()}
                  disabled={updateMutation.isPending}
                  className="px-4 py-1.5 rounded-lg bg-teal-500 text-slate-950 font-semibold text-xs"
                >
                  Save New Version
                </button>
              </div>
            </div>

            <div className="space-y-2">
              <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400">Version History</h4>
              <div className="space-y-2">
                {versions.map((v) => (
                  <div key={v.id} className="bg-slate-950 border border-slate-800 rounded-lg p-3 flex items-start justify-between gap-3">
                    <div className="space-y-1">
                      <div className="text-xs font-semibold text-slate-200 font-mono">
                        v{v.version} — <span className="text-slate-400 font-sans font-normal">{v.change_note || 'Revision'}</span>
                      </div>
                      <div className="text-[11px] text-slate-500 line-clamp-2">{v.system_prompt}</div>
                    </div>
                    {v.version !== selectedAgent.version && (
                      <button
                        onClick={() => rollbackMutation.mutate(v.version)}
                        className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-xs text-teal-300 flex items-center gap-1 shrink-0"
                      >
                        <RotateCcw className="w-3 h-3" /> Rollback
                      </button>
                    )}
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
