import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { APIClient } from '../../api/client';
import { Department } from '../../types';
import { useAuthStore } from '../../stores/authStore';
import {
  Compass,
  TrendingUp,
  Megaphone,
  ShoppingBag,
  Users,
  Sliders,
  LifeBuoy,
  Cpu,
  BarChart3,
  Bot,
} from 'lucide-react';

const DEPARTMENT_ICONS: Record<string, React.ElementType> = {
  STRATEGY: Compass,
  FINANCE: TrendingUp,
  MARKETING: Megaphone,
  SALES: ShoppingBag,
  HR: Users,
  OPERATIONS: Sliders,
  SUPPORT: LifeBuoy,
  TECHNOLOGY: Cpu,
  DATA: BarChart3,
};

const DEFAULT_DEPARTMENTS = [
  { code: 'STRATEGY', name: 'Strategy', description: 'Executive planning, OKR management, competitor benchmarking' },
  { code: 'FINANCE', name: 'Finance', description: 'Financial forecasting, invoice audit, unit economics, budget approval' },
  { code: 'MARKETING', name: 'Marketing', description: 'Content production, campaign management, SEO & outbound messaging' },
  { code: 'SALES', name: 'Sales', description: 'CRM automation, lead qualification, outreach drafting' },
  { code: 'HR', name: 'Human Resources', description: 'Talent recruitment, employee handbook queries, onboarding workflows' },
  { code: 'OPERATIONS', name: 'Operations', description: 'Process optimization, cross-department resource management' },
  { code: 'SUPPORT', name: 'Customer Support', description: 'Automated ticket triage, sentiment evaluation, SLA tracking' },
  { code: 'TECHNOLOGY', name: 'Technology', description: 'Code review, DevOps pipelines, architectural governance' },
  { code: 'DATA', name: 'Data Intelligence', description: 'BI analytics, read-replica SQL queries, anomaly detection' },
];

export const DepartmentGrid: React.FC = () => {
  const { isAuthenticated } = useAuthStore();

  const { data: serverDepts } = useQuery<Department[]>({
    queryKey: ['departments'],
    queryFn: () => APIClient.get<Department[]>('/departments'),
    enabled: isAuthenticated,
  });

  const departments = serverDepts && serverDepts.length > 0
    ? serverDepts.map(d => ({
        code: d.code,
        name: d.name,
        description: d.description || '',
        manager_agent_id: d.manager_agent_id,
        is_active: d.is_active,
      }))
    : DEFAULT_DEPARTMENTS.map(d => ({
        code: d.code,
        name: d.name,
        description: d.description,
        manager_agent_id: null,
        is_active: true,
      }));

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-base font-semibold text-slate-100">Configured Business Departments (9)</h2>
          <p className="text-xs text-slate-400">Department Supervisors and dynamically assigned Specialist Agents</p>
        </div>
        <span className="text-xs font-mono bg-teal-500/10 text-teal-400 px-2 py-0.5 rounded border border-teal-500/20">
          9 Standard Units Ready
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {departments.map((dept) => {
          const Icon = DEPARTMENT_ICONS[dept.code] || Compass;
          return (
            <div
              key={dept.code}
              className="bg-slate-900/40 border border-slate-800/80 hover:border-slate-700/80 rounded-xl p-4 transition group flex flex-col justify-between"
            >
              <div>
                <div className="flex items-center justify-between mb-2">
                  <div className="w-8 h-8 rounded-lg bg-teal-500/10 border border-teal-500/20 flex items-center justify-center text-teal-400 group-hover:bg-teal-500 group-hover:text-slate-950 transition">
                    <Icon className="w-4 h-4" />
                  </div>
                  <span className="text-[10px] font-mono uppercase bg-slate-800 text-slate-400 px-1.5 py-0.5 rounded">
                    {dept.code}
                  </span>
                </div>
                <h3 className="text-sm font-semibold text-slate-200 group-hover:text-white transition">
                  {dept.name}
                </h3>
                <p className="text-xs text-slate-400 mt-1 leading-relaxed line-clamp-2">
                  {dept.description}
                </p>
              </div>

              <div className="mt-4 pt-3 border-t border-slate-800/60 flex items-center justify-between text-xs">
                <span className="flex items-center space-x-1.5 text-slate-400">
                  <Bot className="w-3.5 h-3.5 text-teal-400" />
                  <span>Supervisor Active</span>
                </span>
                <span className="text-[11px] text-teal-400 font-medium">Configured</span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
