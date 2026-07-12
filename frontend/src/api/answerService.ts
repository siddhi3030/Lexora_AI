import type { GenerationOutcome } from '../types/answer';

/**
 * Real backend client (Phase 9) — replaces `mock/answerService.ts` as the
 * default data source. `mock/` is kept for offline component work behind
 * `VITE_USE_MOCK_DATA` (see routes/HomePage.tsx), not deleted.
 *
 * No client-side `planQuery`/`detectState` pre-flight guess here on
 * purpose: the real backend already does an authoritative, free (no LLM
 * call) state-ambiguity check as the first step of `generate()`
 * (generation/state.py) and returns `{kind: 'needs_state'}` when it's
 * unclear — duplicating that heuristic client-side would just be a second
 * place for the two to drift apart.
 */

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000';

export class ApiError extends Error {}

interface SubmitQueryOptions {
  consentConfirmed: boolean;
  stateOverride?: string;
}

export async function submitQuery(
  query: string,
  { consentConfirmed, stateOverride }: SubmitQueryOptions,
): Promise<GenerationOutcome> {
  const response = await fetch(`${API_BASE_URL}/api/query`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      query,
      consent_confirmed: consentConfirmed,
      state_override: stateOverride ?? null,
    }),
  });

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new ApiError(
      typeof body?.detail === 'string' ? body.detail : `Request failed (${response.status})`,
    );
  }

  return response.json() as Promise<GenerationOutcome>;
}
