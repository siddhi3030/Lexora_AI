/**
 * Shared fetch helpers for every real API client (answerService,
 * authService, documentsService) — one error class, one base URL, one
 * "parse JSON or throw with the backend's detail message" behavior,
 * rather than three near-identical copies.
 */

export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000';

export class ApiError extends Error {}

export async function parseJsonOrThrow<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new ApiError(
      typeof body?.detail === 'string' ? body.detail : `Request failed (${response.status})`,
    );
  }
  return response.json() as Promise<T>;
}
