import React, { useEffect, useState } from 'react';
import { QueryClient, QueryClientProvider, useQuery } from '@tanstack/react-query';
import { Navbar } from './components/layout/Navbar';
import { Sidebar } from './components/layout/Sidebar';
import { SystemStatusCard } from './components/dashboard/SystemStatusCard';
import { DepartmentGrid } from './components/dashboard/DepartmentGrid';
import { AuthModal } from './components/auth/AuthModal';
import { DepartmentsPage } from './components/pages/DepartmentsPage';
import { AgentsPage } from './components/pages/AgentsPage';
import { TasksPage } from './components/pages/TasksPage';
import { ApprovalsPage } from './components/pages/ApprovalsPage';
import { ToolsPage } from './components/pages/ToolsPage';
import { MemoryPage } from './components/pages/MemoryPage';
import { AnalyticsPage } from './components/pages/AnalyticsPage';
import { AuditPage } from './components/pages/AuditPage';
import { SettingsPage } from './components/pages/SettingsPage';
import { useAuthStore } from './stores/authStore';
import { APIClient } from './api/client';
import { AnalyticsOverview, Tenant, User } from './types';
import {
  Sparkles,
  ArrowRight,
  ShieldCheck,
  Cpu,
  Layers,
  Lock,
} from 'lucide-react';

const queryClient = new QueryClient();

export const AppContent: React.FC = () => {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const { isAuthenticated, tenant, user, accessToken, setAuth, logout } = useAuthStore();

  // Hydrate authenticated user/tenant profile on page refresh
  useEffect(() => {
    if (accessToken && (!user || !tenant)) {
      APIClient.get<{ user: User; tenant: Tenant }>('/auth/me')
        .then((res) => setAuth(res.user, res.tenant, accessToken))
        .catch(() => logout());
    }
  }, [accessToken, user, tenant, setAuth, logout]);

  const { data: overview } = useQuery<AnalyticsOverview>({
    queryKey: ['analytics-overview'],
    queryFn: () => APIClient.get<AnalyticsOverview>('/analytics/overview'),
    enabled: isAuthenticated,
    refetchInterval: 15000,
  });

  const renderContent = () => {
    switch (activeTab) {
      case 'departments':
        return <DepartmentsPage />;
      case 'workforce':
        return <AgentsPage />;
      case 'tasks':
        return <TasksPage onNavigateApprovals={() => setActiveTab('approvals')} />;
      case 'approvals':
        return <ApprovalsPage />;
      case 'tools':
        return <ToolsPage />;
      case 'memory':
        return <MemoryPage />;
      case 'analytics':
        return <AnalyticsPage />;
      case 'audit':
        return <AuditPage />;
      case 'settings':
        return <SettingsPage />;
      default:
        return (
          <div className="space-y-8">
            <div className="relative overflow-hidden rounded-2xl bg-gradient-to-r from-teal-950/60 via-slate-900 to-slate-900 border border-teal-500/20 p-6">
              <div className="relative z-10 max-w-2xl space-y-3">
                <div className="inline-flex items-center space-x-2 px-2.5 py-1 rounded-full bg-teal-500/10 border border-teal-500/20 text-teal-400 text-xs font-mono">
                  <Sparkles className="w-3.5 h-3.5" />
                  <span>Enterprise Command Center</span>
                </div>
                <h2 className="text-2xl font-bold tracking-tight text-white">
                  {isAuthenticated && tenant
                    ? `Active Organization: ${tenant.name}`
                    : 'Universal Multi-Agent AI Business Operating System'}
                </h2>
                <p className="text-sm text-slate-300 leading-relaxed">
                  Centralized business execution platform coordinating a Master Orchestrator, 9 Department
                  Supervisors, and configurable Specialists through a policy-governed Tool Gateway and Human-in-the-Loop approvals.
                </p>
                {!isAuthenticated ? (
                  <button
                    onClick={() => setAuthModalOpen(true)}
                    className="inline-flex items-center space-x-2 px-4 py-2 rounded-lg bg-teal-500 hover:bg-teal-400 text-slate-950 font-semibold text-xs transition"
                  >
                    <span>Launch New Tenant</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                ) : (
                  <div className="flex flex-wrap gap-2 pt-1">
                    <button
                      onClick={() => setActiveTab('tasks')}
                      className="inline-flex items-center space-x-1.5 px-3.5 py-1.5 rounded-lg bg-teal-500 hover:bg-teal-400 text-slate-950 font-semibold text-xs"
                    >
                      <span>Run Initiative</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </button>
                    <button
                      onClick={() => setActiveTab('approvals')}
                      className="inline-flex items-center space-x-1.5 px-3.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-100 border border-slate-700 text-xs"
                    >
                      <span>Approval Queue ({overview?.summary.pending_approvals ?? 0})</span>
                    </button>
                  </div>
                )}
              </div>
              <div className="absolute -right-12 -bottom-12 w-64 h-64 rounded-full bg-teal-500/10 blur-3xl pointer-events-none" />
            </div>

            {isAuthenticated && overview && (
              <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
                <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-4">
                  <div className="text-[11px] text-slate-400">Deployed Agents</div>
                  <div className="text-xl font-bold text-white mt-0.5">{overview.summary.agents_deployed}</div>
                </div>
                <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-4">
                  <div className="text-[11px] text-slate-400">Executed Tasks</div>
                  <div className="text-xl font-bold text-teal-400 mt-0.5">{overview.summary.total_tasks}</div>
                </div>
                <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-4">
                  <div className="text-[11px] text-slate-400">Pending Approvals</div>
                  <div className="text-xl font-bold text-amber-400 mt-0.5">{overview.summary.pending_approvals}</div>
                </div>
                <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-4">
                  <div className="text-[11px] text-slate-400">Indexed Documents</div>
                  <div className="text-xl font-bold text-sky-400 mt-0.5">{overview.summary.documents_indexed}</div>
                </div>
                <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-4">
                  <div className="text-[11px] text-slate-400">Eval Score</div>
                  <div className="text-xl font-bold text-emerald-400 mt-0.5">{overview.summary.eval_avg_score_pct}%</div>
                </div>
              </div>
            )}

            <SystemStatusCard />

            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div className="bg-slate-900/40 border border-slate-800 p-4 rounded-xl space-y-2">
                <div className="flex items-center space-x-2 text-teal-400 text-xs font-semibold">
                  <Lock className="w-4 h-4" />
                  <span>Enterprise Data Isolation</span>
                </div>
                <p className="text-xs text-slate-400">
                  Strict tenant separation, role-based access controls, and immutable compliance audit trails.
                </p>
              </div>
              <div className="bg-slate-900/40 border border-slate-800 p-4 rounded-xl space-y-2">
                <div className="flex items-center space-x-2 text-teal-400 text-xs font-semibold">
                  <Cpu className="w-4 h-4" />
                  <span>Autonomous Orchestration</span>
                </div>
                <p className="text-xs text-slate-400">
                  Coordinated multi-department workflows with stateful execution, live monitoring, and flexible AI models.
                </p>
              </div>
              <div className="bg-slate-900/40 border border-slate-800 p-4 rounded-xl space-y-2">
                <div className="flex items-center space-x-2 text-teal-400 text-xs font-semibold">
                  <ShieldCheck className="w-4 h-4" />
                  <span>Human Governance</span>
                </div>
                <p className="text-xs text-slate-400">
                  High-impact external actions automatically pause with tamper-evident payloads until approved.
                </p>
              </div>
              <div className="bg-slate-900/40 border border-slate-800 p-4 rounded-xl space-y-2">
                <div className="flex items-center space-x-2 text-teal-400 text-xs font-semibold">
                  <Layers className="w-4 h-4" />
                  <span>Policy-Controlled Actions</span>
                </div>
                <p className="text-xs text-slate-400">
                  Validation checks, safety screening, duplicate protection, and encrypted connector credentials.
                </p>
              </div>
            </div>

            <DepartmentGrid />
          </div>
        );
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-slate-950 text-slate-100">
      <Navbar onOpenAuth={() => setAuthModalOpen(true)} />

      <div className="flex-1 flex overflow-hidden">
        <Sidebar
          activeTab={activeTab}
          setActiveTab={setActiveTab}
          pendingApprovals={overview?.summary.pending_approvals ?? 0}
        />
        <main className="flex-1 overflow-y-auto p-6 md:p-8">{renderContent()}</main>
      </div>

      <AuthModal isOpen={authModalOpen} onClose={() => setAuthModalOpen(false)} />
    </div>
  );
};

export const App: React.FC = () => {
  return (
    <QueryClientProvider client={queryClient}>
      <AppContent />
    </QueryClientProvider>
  );
};

export default App;
