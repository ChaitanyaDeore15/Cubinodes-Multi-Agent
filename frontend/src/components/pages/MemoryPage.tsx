import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { APIClient } from '../../api/client';
import { MemoryDocument, MemoryMatch } from '../../types';
import { useAuthStore } from '../../stores/authStore';
import { Database, Search, Upload, Trash2, AlertCircle, FileText } from 'lucide-react';

export const MemoryPage: React.FC = () => {
  const { isAuthenticated } = useAuthStore();
  const qc = useQueryClient();
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [scope, setScope] = useState('ENTERPRISE');
  const [searchQuery, setSearchQuery] = useState('');
  const [matches, setMatches] = useState<MemoryMatch[]>([]);
  const [error, setError] = useState<string | null>(null);

  const { data: docs = [] } = useQuery<MemoryDocument[]>({
    queryKey: ['memory-docs'],
    queryFn: () => APIClient.get<MemoryDocument[]>('/memory/documents'),
    enabled: isAuthenticated,
  });

  const ingestMutation = useMutation({
    mutationFn: () => APIClient.post('/memory/documents', { title, content, filename: `${title.toLowerCase().replace(/[^a-z0-9]/g, '_') || 'doc'}.md`, scope }),
    onSuccess: () => {
      setTitle('');
      setContent('');
      setError(null);
      qc.invalidateQueries({ queryKey: ['memory-docs'] });
    },
    onError: (err: Error) => setError(err.message),
  });

  const uploadMutation = useMutation({
    mutationFn: (file: File) => {
      const fd = new FormData();
      fd.append('file', file);
      fd.append('title', file.name);
      fd.append('scope', scope);
      return APIClient.upload('/memory/documents/upload', fd);
    },
    onSuccess: () => {
      setError(null);
      qc.invalidateQueries({ queryKey: ['memory-docs'] });
    },
    onError: (err: Error) => setError(err.message),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => APIClient.delete(`/memory/documents/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['memory-docs'] }),
  });

  const searchMutation = useMutation({
    mutationFn: () => APIClient.post<MemoryMatch[]>('/memory/search', { query: searchQuery, top_k: 5 }),
    onSuccess: (res) => setMatches(res),
    onError: (err: Error) => setError(err.message),
  });

  if (!isAuthenticated) {
    return (
      <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-8 text-center text-sm text-slate-400">
        Sign in to access Shared Business Memory and Hybrid RAG.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white">Shared Business Memory & Document RAG</h2>
        <p className="text-xs text-slate-400 mt-1">
          Tenant-isolated S3-compatible document ingestion, sliding-window chunking, prompt injection scanning, and hybrid vector + BM25 retrieval.
        </p>
      </div>

      {error && (
        <div className="p-3 bg-rose-950/40 border border-rose-800/60 rounded-lg text-rose-300 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            ingestMutation.mutate();
          }}
          className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 space-y-3"
        >
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <Upload className="w-4 h-4 text-teal-400" /> Ingest Business Document
          </h3>
          <div className="flex gap-2">
            <input
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Document Title (e.g. Q3 Pricing Policy)"
              className="flex-1 bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs text-slate-100"
            />
            <select
              value={scope}
              onChange={(e) => setScope(e.target.value)}
              className="bg-slate-950 border border-slate-800 rounded-lg px-2 py-2 text-xs text-slate-100"
            >
              <option value="ENTERPRISE">ENTERPRISE</option>
              <option value="DEPARTMENT">DEPARTMENT</option>
              <option value="AGENT_WORKING">AGENT_WORKING</option>
            </select>
          </div>
          <textarea
            required
            rows={4}
            value={content}
            onChange={(e) => setContent(e.target.value)}
            placeholder="Paste Markdown/policy/SOP content here..."
            className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs text-slate-100"
          />
          <div className="flex flex-wrap items-center justify-between gap-2">
            <label className="text-xs text-teal-400 hover:text-teal-300 cursor-pointer flex items-center gap-1.5">
              <FileText className="w-3.5 h-3.5" /> Upload PDF/MD/TXT/CSV
              <input
                type="file"
                className="hidden"
                accept=".pdf,.md,.txt,.csv,.json"
                onChange={(e) => e.target.files?.[0] && uploadMutation.mutate(e.target.files[0])}
              />
            </label>
            <button
              type="submit"
              disabled={ingestMutation.isPending}
              className="px-4 py-1.5 rounded-lg bg-teal-500 text-slate-950 font-semibold text-xs"
            >
              Index Document
            </button>
          </div>
        </form>

        <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 space-y-3">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <Search className="w-4 h-4 text-teal-400" /> Hybrid Vector + BM25 Search
          </h3>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              searchMutation.mutate();
            }}
            className="flex gap-2"
          >
            <input
              required
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Ask about company policies, SOPs, financials..."
              className="flex-1 bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs text-slate-100"
            />
            <button type="submit" className="px-4 py-2 rounded-lg bg-teal-500 text-slate-950 font-semibold text-xs">
              Search
            </button>
          </form>
          <div className="space-y-2 max-h-64 overflow-y-auto">
            {matches.length === 0 ? (
              <div className="text-xs text-slate-500 py-4 text-center">No matches yet.</div>
            ) : (
              matches.map((m) => (
                <div key={m.chunk_id} className="bg-slate-950 border border-slate-800 rounded-lg p-3 text-xs space-y-1">
                  <div className="flex items-center justify-between font-mono text-[10px]">
                    <span className="text-teal-300">{m.document_title} ({m.scope})</span>
                    <span className="text-emerald-400">score: {m.score} (v:{m.dense_score} kw:{m.sparse_score})</span>
                  </div>
                  <p className="text-slate-300 line-clamp-3">{m.chunk_text}</p>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      <div className="bg-slate-900/40 border border-slate-800 rounded-xl p-4 space-y-3">
        <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-2">
          <Database className="w-4 h-4 text-teal-400" /> Indexed Documents ({docs.length})
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {docs.map((d) => (
            <div key={d.id} className="bg-slate-950 border border-slate-800 rounded-lg p-3 flex justify-between gap-2">
              <div className="space-y-1">
                <div className="text-xs font-semibold text-white">{d.title}</div>
                <div className="text-[10px] font-mono text-slate-400">
                  {d.scope} • {d.source_type} • {d.chunk_count} chunks • {d.storage_backend}
                </div>
              </div>
              <button onClick={() => deleteMutation.mutate(d.id)} className="text-slate-500 hover:text-rose-400">
                <Trash2 className="w-3.5 h-3.5" />
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
