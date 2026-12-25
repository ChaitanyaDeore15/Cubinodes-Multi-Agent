import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { APIClient } from '../../api/client';
import { SystemStatus } from '../../types';
import { Database, Zap, Server, CheckCircle2, AlertTriangle, RefreshCw, Cpu } from 'lucide-react';

export const SystemStatusCard: React.FC = () => {
  const { data, isLoading, isError, refetch, isFetching } = useQuery<SystemStatus>({
    queryKey: ['system-readiness'],
    queryFn: () => APIClient.get<SystemStatus>('/health/ready'),
    refetchInterval: 10000,
  });

  return (
    <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 backdrop-blur-sm">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center space-x-2.5">
          <Server className="w-5 h-5 text-teal-400" />
          <h3 className="font-semibold text-slate-100 text-sm">Infrastructure Connectivity & Health</h3>
        </div>
        <button
          onClick={() => refetch()}
          className="p-1 rounded-md text-slate-400 hover:text-white hover:bg-slate-800 transition"
          title="Refresh Probes"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isFetching ? 'animate-spin text-teal-400' : ''}`} />
        </button>
      </div>

      {isLoading ? (
        <div className="text-xs text-slate-400 animate-pulse">Probing system services...</div>
      ) : isError || !data ? (
        <div className="p-3 bg-amber-950/40 border border-amber-800/60 rounded-lg flex items-center space-x-3 text-amber-300 text-xs">
          <AlertTriangle className="w-4 h-4 shrink-0 text-amber-400" />
          <span>Backend service offline or unreachable. Please verify FastAPI backend is running on port 8000.</span>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
          <div className="bg-slate-950/70 border border-slate-800/80 p-3 rounded-lg flex items-center justify-between">
            <div className="space-y-0.5">
              <span className="text-[11px] font-medium text-slate-400">FastAPI Core</span>
              <div className="text-xs font-semibold text-slate-200">
                {data.status === 'ready' ? 'Operational' : 'Degraded'}
              </div>
            </div>
            <span className="flex items-center text-xs text-emerald-400 font-medium">
              <CheckCircle2 className="w-4 h-4 mr-1" /> Online
            </span>
          </div>

          <div className="bg-slate-950/70 border border-slate-800/80 p-3 rounded-lg flex items-center justify-between">
            <div className="space-y-0.5">
              <span className="text-[11px] font-medium text-slate-400 flex items-center gap-1">
                <Database className="w-3 h-3 text-teal-400" /> Database ({data.database?.dialect || 'SQL'})
              </span>
              <div className="text-xs font-semibold text-slate-200">
                {data.database?.connected ? `${data.database.latency_ms} ms` : 'Disconnected'}
              </div>
            </div>
            <span className={`flex items-center text-xs font-medium ${data.database?.connected ? 'text-emerald-400' : 'text-rose-400'}`}>
              {data.database?.connected ? <CheckCircle2 className="w-4 h-4 mr-1" /> : <AlertTriangle className="w-4 h-4 mr-1" />}
              {data.database?.connected ? 'Active' : 'Down'}
            </span>
          </div>

          <div className="bg-slate-950/70 border border-slate-800/80 p-3 rounded-lg flex items-center justify-between">
            <div className="space-y-0.5">
              <span className="text-[11px] font-medium text-slate-400 flex items-center gap-1">
                <Zap className="w-3 h-3 text-teal-400" /> Redis Bus
              </span>
              <div className="text-xs font-semibold text-slate-200">
                {data.redis?.connected
                  ? `${data.redis.latency_ms} ms`
                  : data.redis?.fallback_active
                  ? 'Memory Buffer'
                  : 'Active'}
              </div>
            </div>
            <span className="flex items-center text-xs text-emerald-400 font-medium">
              <CheckCircle2 className="w-4 h-4 mr-1" /> Ready
            </span>
          </div>

          <div className="bg-slate-950/70 border border-slate-800/80 p-3 rounded-lg flex items-center justify-between">
            <div className="space-y-0.5">
              <span className="text-[11px] font-medium text-slate-400 flex items-center gap-1">
                <Cpu className="w-3 h-3 text-teal-400" /> LLM / Storage
              </span>
              <div className="text-xs font-semibold text-slate-200">
                {data.llm?.any_configured ? data.llm.default_provider.toUpperCase() : 'Structural'} / {data.storage?.backend === 's3' ? 'S3' : 'Local'}
              </div>
            </div>
            <span className={`flex items-center text-xs font-medium ${data.llm?.any_configured ? 'text-emerald-400' : 'text-amber-400'}`}>
              <CheckCircle2 className="w-4 h-4 mr-1" /> {data.llm?.any_configured ? 'Live' : 'No Key'}
            </span>
          </div>
        </div>
      )}
    </div>
  );
};
