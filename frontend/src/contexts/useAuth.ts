import { createContext, useContext } from 'react';
import type { User } from '../types/user';

/**
 * Context object + hook live here (not AuthContext.tsx) so that file can
 * export only the `AuthProvider` component — react-refresh/only-export-
 * components requires component-only exports for fast refresh to work.
 */
export interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  refresh: () => Promise<void>;
}

export const AuthContext = createContext<AuthContextValue | null>(null);

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within an AuthProvider');
  return ctx;
}
