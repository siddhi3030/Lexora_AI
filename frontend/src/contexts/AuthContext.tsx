import { useEffect, useState, type ReactNode } from 'react';
import {
  fetchCurrentUser,
  login as apiLogin,
  logout as apiLogout,
  register as apiRegister,
} from '../api/authService';
import type { User } from '../types/user';
import { AuthContext } from './useAuth';

/**
 * Feature #5 auth state, shared between Masthead (sign in/out control) and
 * HomePage (needs to know whether to show the "include my documents"
 * toggle) without prop-drilling through the react-router Outlet.
 * `user` is resolved from the real session cookie on first load
 * (fetchCurrentUser -> GET /api/auth/me) — logged-out is the default,
 * confirmed state, not an assumption.
 */
export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let ignore = false;
    fetchCurrentUser()
      .then((u) => {
        if (!ignore) setUser(u);
      })
      .finally(() => {
        if (!ignore) setLoading(false);
      });
    return () => {
      ignore = true;
    };
  }, []);

  const refresh = async () => {
    setUser(await fetchCurrentUser());
  };

  const login = async (email: string, password: string) => {
    setUser(await apiLogin(email, password));
  };

  const register = async (email: string, password: string) => {
    setUser(await apiRegister(email, password));
  };

  const logout = async () => {
    await apiLogout();
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refresh }}>
      {children}
    </AuthContext.Provider>
  );
}
