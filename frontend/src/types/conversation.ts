import type { GenerationOutcome } from './answer';

/** Feature #4. Mirrors backend/app/routers/conversations.py's response models. */
export interface ConversationResponse {
  conversation_id: string;
}

export interface MessageResponse {
  role: 'user' | 'assistant';
  query: string | null;
  outcome: GenerationOutcome | null;
  created_at: string;
}
