import React from 'react';
import {
  LayoutDashboard,
  Building,
  Bot,
  ListTodo,
  ShieldAlert,
  Wrench,
  Database,
  BarChart3,
  History,
  Settings,
} from 'lucide-react';

interface SidebarProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
  pendingApprovals?: number;
}

export const Sidebar: React.FC<SidebarProps> = ({ activeTab, setActiveTab, pendingApprovals = 0 }) => {
  const navItems = [
    { id: 'dashboard', label: 'Executive Dashboard', icon: LayoutDashboard },
    { id: 'departments', label: 'Departments', icon: Building },
    { id: 'workforce', label: 'Agent Workforce', icon: Bot },
    { id: 'tasks', label: 'Task Orchestrator', icon: ListTodo },
    {
      id: 'approvals',
      label: 'Human Governance',
      icon: ShieldAlert,
      badge: pendingApprovals > 0 ? `${pendingApprovals} pending` : undefined,
      badgeAlert: pendingApprovals > 0,
    },
    { id: 'tools', label: 'Tool Gateway', icon: Wrench },
    { id: 'memory', label: 'Shared Memory & RAG', icon: Database },
    { id: 'analytics', label: 'Analytics & Evals', icon: BarChart3 },
    { id: 'audit', label: 'Audit Trail', icon: History },
    { id: 'settings', label: 'System Settings', icon: Settings },
  ];

  return (
    <aside className="w-64 border-r border-slate-800 bg-slate-900/40 p-4 flex flex-col justify-between shrink-0 overflow-y-auto">
      <div className="space-y-5">
        <div className="text-[11px] font-semibold tracking-wider uppercase text-slate-400 px-3">
          Control Plane
        </div>
        <nav className="space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-sm font-medium transition ${
                  isActive
                    ? 'bg-teal-500/15 text-teal-300 border border-teal-500/30'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/50 border border-transparent'
                }`}
              >
                <div className="flex items-center space-x-2.5 truncate">
                  <Icon className={`w-4 h-4 shrink-0 ${isActive ? 'text-teal-400' : 'text-slate-400'}`} />
                  <span className="truncate">{item.label}</span>
                </div>
                {item.badge && (
                  <span
                    className={`text-[10px] font-mono px-1.5 py-0.5 rounded border shrink-0 ${
                      item.badgeAlert
                        ? 'bg-amber-500/20 text-amber-300 border-amber-500/40'
                        : 'bg-slate-800 text-slate-400 border-slate-700'
                    }`}
                  >
                    {item.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>
      </div>

      <div className="p-3 bg-slate-950/60 rounded-xl border border-slate-800/80 mt-6">
        <div className="flex items-center space-x-2 text-xs text-slate-400 mb-1">
          <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
          <span className="font-semibold text-slate-300">AIBOS v1.0 Platform</span>
        </div>
        <p className="text-[11px] text-slate-400">
          All 6 phases active: LangGraph orchestration, Tool Gateway, HITL, RAG, Evals & RLS.
        </p>
      </div>
    </aside>
  );
};
