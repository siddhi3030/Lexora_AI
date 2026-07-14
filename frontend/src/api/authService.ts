import type { User } from '../types/user';
import { API_BASE_URL, parseJsonOrThrow } from './http';

/**
 * Real backend auth client (Feature #5) — server-side sessions via an
 * httpOnly cookie (backend/app/routers/auth.py), not a token the client
 * ever holds or stores itself. Every call needs `credentials: 'include'`
 * for the cookie to actually flow cross-origin (5173 -> 8000).
 */

export async function register(email: string, password: string): Promise<User> {
  const response = await fetch(`${API_BASE_URL}/api/auth/register`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  });
  return parseJsonOrThrow<User>(response);
}

export async function login(email: string, password: string): Promise<User> {
  const response = await fetch(`${API_BASE_URL}/api/auth/login`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  });
  return parseJsonOrThrow<User>(response);
}

export async function logout(): Promise<void> {
  await fetch(`${API_BASE_URL}/api/auth/logout`, { method: 'POST', credentials: 'include' });
}

/** Returns null for a logged-out caller (401), rather than throwing —
 * "am I logged in" is a normal, expected state to check on every load. */
export async function fetchCurrentUser(): Promise<User | null> {
  const response = await fetch(`${API_BASE_URL}/api/auth/me`, { credentials: 'include' });
  if (response.status === 401) return null;
  return parseJsonOrThrow<User>(response);
}
