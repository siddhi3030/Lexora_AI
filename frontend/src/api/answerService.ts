import type { GenerationOutcome } from '../types/answer';
import { API_BASE_URL, parseJsonOrThrow } from './http';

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
 *
 * `credentials: 'include'` (Feature #5): sends the httpOnly session
 * cookie cross-origin (5173 -> 8000) so a logged-in query can resolve
 * `user_id` server-side; harmless/ignored for a logged-out caller.
 */

export { ApiError } from './http';

interface SubmitQueryOptions {
  consentConfirmed: boolean;
  stateOverride?: string;
  includePersonalDocuments?: boolean;
}

export async function submitQuery(
  query: string,
  { consentConfirmed, stateOverride, includePersonalDocuments }: SubmitQueryOptions,
): Promise<GenerationOutcome> {
  const response = await fetch(`${API_BASE_URL}/api/query`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      query,
      consent_confirmed: consentConfirmed,
      state_override: stateOverride ?? null,
      include_personal_documents: includePersonalDocuments ?? false,
    }),
  });

  return parseJsonOrThrow<GenerationOutcome>(response);
}
