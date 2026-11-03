import { create } from 'zustand';
import { User, Tenant } from '../types';

interface AuthState {
  user: User | null;
  tenant: Tenant | null;
  accessToken: string | null;
  isAuthenticated: boolean;
  setAuth: (user: User, tenant: Tenant, token: string) => void;
  logout: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  tenant: null,
  accessToken: localStorage.getItem('aibos_access_token'),
  isAuthenticated: !!localStorage.getItem('aibos_access_token'),

  setAuth: (user, tenant, token) => {
    localStorage.setItem('aibos_access_token', token);
    set({ user, tenant, accessToken: token, isAuthenticated: true });
  },

  logout: () => {
    localStorage.removeItem('aibos_access_token');
    set({ user: null, tenant: null, accessToken: null, isAuthenticated: false });
  },
}));
