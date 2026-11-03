import React from 'react';
import {
  LayoutDashboard,
  Building,
  Bot,
  ListTodo,
  ShieldAlert,
  Database,
  History,
  Settings,
} from 'lucide-react';

interface SidebarProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ activeTab, setActiveTab }) => {
  const navItems = [
    { id: 'dashboard', label: 'Executive Dashboard', icon: LayoutDashboard },
    { id: 'departments', label: 'Departments (9)', icon: Building },
    { id: 'workforce', label: 'Agent Workforce', icon: Bot, badge: 'Phase 2' },
    { id: 'tasks', label: 'Task Execution', icon: ListTodo, badge: 'Phase 4' },
    { id: 'approvals', label: 'Human Governance', icon: ShieldAlert, badge: 'Phase 3' },
    { id: 'memory', label: 'Shared Memory & RAG', icon: Database, badge: 'Phase 5' },
    { id: 'audit', label: 'Audit Trail', icon: History },
    { id: 'settings', label: 'System Settings', icon: Settings },
  ];

  return (
    <aside className="w-64 border-r border-slate-800 bg-slate-900/40 p-4 flex flex-col justify-between shrink-0">
      <div className="space-y-6">
        <div className="text-xs font-semibold tracking-wider uppercase text-slate-400 px-3">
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
                className={`w-full flex items-center justify-between px-3 py-2.5 rounded-lg text-sm font-medium transition ${
                  isActive
                    ? 'bg-teal-500/15 text-teal-300 border border-teal-500/30'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/50'
                }`}
              >
                <div className="flex items-center space-x-3">
                  <Icon className={`w-4 h-4 ${isActive ? 'text-teal-400' : 'text-slate-400'}`} />
                  <span>{item.label}</span>
                </div>
                {item.badge && (
                  <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-800 text-slate-400 border border-slate-700">
                    {item.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>
      </div>

      <div className="p-3 bg-slate-950/60 rounded-xl border border-slate-800/80">
        <div className="flex items-center space-x-2 text-xs text-slate-400 mb-1">
          <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
          <span className="font-semibold text-slate-300">Phase 1 Milestone</span>
        </div>
        <p className="text-[11px] text-slate-400">
          Core multi-tenant auth, PostgreSQL RLS readiness, & health check engine operational.
        </p>
      </div>
    </aside>
  );
};
