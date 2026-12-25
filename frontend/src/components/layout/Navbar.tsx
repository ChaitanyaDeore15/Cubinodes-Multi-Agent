import React from 'react';
import { useAuthStore } from '../../stores/authStore';
import { ShieldCheck, Building2, UserCircle, LogOut } from 'lucide-react';

interface NavbarProps {
  onOpenAuth: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({ onOpenAuth }) => {
  const { user, tenant, isAuthenticated, logout } = useAuthStore();

  return (
    <header className="h-16 border-b border-slate-800 bg-slate-900/60 backdrop-blur-md px-6 flex items-center justify-between sticky top-0 z-30">
      <div className="flex items-center space-x-3">
        <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-teal-500 to-emerald-400 flex items-center justify-center shadow-lg shadow-teal-500/20">
          <ShieldCheck className="w-5 h-5 text-slate-950 font-bold" />
        </div>
        <div>
          <h1 className="text-lg font-bold tracking-tight text-white flex items-center gap-2">
            AIBOS <span className="text-[10px] uppercase px-2 py-0.5 rounded-full bg-teal-500/10 text-teal-400 font-semibold tracking-wider border border-teal-500/20">Enterprise</span>
          </h1>
          <p className="text-xs text-slate-400">Universal Multi-Agent Business Operating System</p>
        </div>
      </div>

      <div className="flex items-center space-x-4">
        {isAuthenticated && tenant ? (
          <div className="flex items-center space-x-3 bg-slate-800/80 border border-slate-700/60 px-3.5 py-1.5 rounded-lg text-sm">
            <Building2 className="w-4 h-4 text-teal-400" />
            <span className="font-medium text-slate-200">{tenant.name}</span>
            <span className="text-xs bg-teal-950 text-teal-300 border border-teal-800/60 px-2 py-0.5 rounded font-mono">
              {tenant.tier}
            </span>
            <div className="h-4 w-px bg-slate-700 mx-1" />
            <div className="flex items-center space-x-2">
              <UserCircle className="w-4 h-4 text-slate-400" />
              <span className="text-slate-300 text-xs">{user?.full_name}</span>
            </div>
            <button
              onClick={logout}
              title="Logout"
              className="text-slate-400 hover:text-rose-400 transition ml-2"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        ) : (
          <button
            onClick={onOpenAuth}
            className="px-4 py-1.5 rounded-lg bg-teal-500 hover:bg-teal-400 text-slate-950 font-semibold text-sm transition shadow-md shadow-teal-500/20"
          >
            Sign In / Register
          </button>
        )}
      </div>
    </header>
  );
};
