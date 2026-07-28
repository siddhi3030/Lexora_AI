import type { LanguageCode } from '../i18n/languagePreference';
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
 *
 * `preferredLanguage` (Phase A, Hindi support): the backend detects the
 * query's own language independently and never trusts this alone (a user
 * can type in either language regardless of the UI toggle) — this only
 * controls which language the ANSWER is translated into for display, per
 * 04_ANSWER_SCHEMA_AND_PROMPTS.md/06_COMPLIANCE_SAFETY_CHECKLIST.md's
 * read requirement for this feature.
 */

export { ApiError } from './http';

interface SubmitQueryOptions {
  consentConfirmed: boolean;
  stateOverride?: string;
  includePersonalDocuments?: boolean;
  preferredLanguage?: LanguageCode;
}

export async function submitQuery(
  query: string,
  {
    consentConfirmed,
    stateOverride,
    includePersonalDocuments,
    preferredLanguage,
  }: SubmitQueryOptions,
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
      preferred_language: preferredLanguage ?? 'en',
    }),
  });

  return parseJsonOrThrow<GenerationOutcome>(response);
}
