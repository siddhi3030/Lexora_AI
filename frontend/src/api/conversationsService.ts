import type { GenerationOutcome } from '../types/answer';
import type { ConversationResponse, MessageResponse } from '../types/conversation';
import { API_BASE_URL, parseJsonOrThrow } from './http';

/** Feature #4 (multi-turn conversation) client — backend/app/routers/conversations.py.
 * Additive: does not touch answerService.ts's submitQuery, which still hits the
 * unmodified, existing /api/query directly for the first question in a thread. */

export async function createConversation(
  seedQuery: string,
  seedOutcome: GenerationOutcome,
): Promise<ConversationResponse> {
  const response = await fetch(`${API_BASE_URL}/api/conversations`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ seed_query: seedQuery, seed_outcome: seedOutcome }),
  });
  return parseJsonOrThrow<ConversationResponse>(response);
}

export async function submitFollowup(
  conversationId: string,
  query: string,
  { consentConfirmed, stateOverride }: { consentConfirmed: boolean; stateOverride?: string },
): Promise<GenerationOutcome> {
  const response = await fetch(`${API_BASE_URL}/api/conversations/${conversationId}/messages`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      query,
      consent_confirmed: consentConfirmed,
      state_override: stateOverride ?? null,
    }),
  });
  return parseJsonOrThrow<GenerationOutcome>(response);
}

export async function listConversationMessages(conversationId: string): Promise<MessageResponse[]> {
  const response = await fetch(`${API_BASE_URL}/api/conversations/${conversationId}/messages`, {
    credentials: 'include',
  });
  return parseJsonOrThrow<MessageResponse[]>(response);
}
