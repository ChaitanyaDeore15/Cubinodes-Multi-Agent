import React, { useState } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Navbar } from './components/layout/Navbar';
import { Sidebar } from './components/layout/Sidebar';
import { SystemStatusCard } from './components/dashboard/SystemStatusCard';
import { DepartmentGrid } from './components/dashboard/DepartmentGrid';
import { AuthModal } from './components/auth/AuthModal';
import { useAuthStore } from './stores/authStore';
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
  const { isAuthenticated, tenant } = useAuthStore();

  return (
    <div className="min-h-screen flex flex-col bg-slate-950 text-slate-100">
      <Navbar onOpenAuth={() => setAuthModalOpen(true)} />

      <div className="flex-1 flex overflow-hidden">
        <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} />

        <main className="flex-1 overflow-y-auto p-8 space-y-8">
          {/* Top Hero Banner */}
          <div className="relative overflow-hidden rounded-2xl bg-gradient-to-r from-teal-950/60 via-slate-900 to-slate-900 border border-teal-500/20 p-6">
            <div className="relative z-10 max-w-2xl space-y-3">
              <div className="inline-flex items-center space-x-2 px-2.5 py-1 rounded-full bg-teal-500/10 border border-teal-500/20 text-teal-400 text-xs font-mono">
                <Sparkles className="w-3.5 h-3.5" />
                <span>Phase 1 Milestone Online: Foundation & Tenant Isolation</span>
              </div>
              <h2 className="text-2xl font-bold tracking-tight text-white">
                {isAuthenticated && tenant
                  ? `Active Organization: ${tenant.name}`
                  : 'Universal Multi-Agent AI Business Operating System'}
              </h2>
              <p className="text-sm text-slate-300 leading-relaxed">
                Centralized business execution platform orchestrating specialized department agents
                under strict human governance, Row-Level Security, and central Tool Gateway execution.
              </p>
              {!isAuthenticated && (
                <button
                  onClick={() => setAuthModalOpen(true)}
                  className="inline-flex items-center space-x-2 px-4 py-2 rounded-lg bg-teal-500 hover:bg-teal-400 text-slate-950 font-semibold text-xs transition"
                >
                  <span>Launch New Tenant</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </button>
              )}
            </div>

            <div className="absolute -right-12 -bottom-12 w-64 h-64 rounded-full bg-teal-500/10 blur-3xl pointer-events-none" />
          </div>

          {/* Infrastructure Health Status */}
          <SystemStatusCard />

          {/* Core Feature Pillars */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="bg-slate-900/40 border border-slate-800 p-4 rounded-xl space-y-2">
              <div className="flex items-center space-x-2 text-teal-400 text-xs font-semibold">
                <Lock className="w-4 h-4" />
                <span>Zero-Trust RLS</span>
              </div>
              <p className="text-xs text-slate-400">
                PostgreSQL Row-Level Security ensures mathematical tenant data isolation.
              </p>
            </div>

            <div className="bg-slate-900/40 border border-slate-800 p-4 rounded-xl space-y-2">
              <div className="flex items-center space-x-2 text-teal-400 text-xs font-semibold">
                <Cpu className="w-4 h-4" />
                <span>LangGraph Core</span>
              </div>
              <p className="text-xs text-slate-400">
                Hierarchical multi-agent state machines with checkpointing and state resumption.
              </p>
            </div>

            <div className="bg-slate-900/40 border border-slate-800 p-4 rounded-xl space-y-2">
              <div className="flex items-center space-x-2 text-teal-400 text-xs font-semibold">
                <ShieldCheck className="w-4 h-4" />
                <span>Human-in-the-Loop</span>
              </div>
              <p className="text-xs text-slate-400">
                Tier 3 consequential actions halt until explicit human authorization is granted.
              </p>
            </div>

            <div className="bg-slate-900/40 border border-slate-800 p-4 rounded-xl space-y-2">
              <div className="flex items-center space-x-2 text-teal-400 text-xs font-semibold">
                <Layers className="w-4 h-4" />
                <span>Central Tool Gateway</span>
              </div>
              <p className="text-xs text-slate-400">
                Idempotency, parameter schema checks, and cryptographic audit trails for all tools.
              </p>
            </div>
          </div>

          {/* 9 Business Departments */}
          <DepartmentGrid />
        </main>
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
