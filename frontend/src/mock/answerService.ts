import type { AnswerObject } from '../types/answer';
import { depositAnswer, escalationAnswer, refundAnswer } from './mockAnswers';

/**
 * Phase 2 stand-in for the real backend call. Phase 9 replaces the body with
 * a fetch against the FastAPI answer endpoint — the signature
 * (query) => Promise<AnswerObject> is the part that must not change.
 *
 * Scenario routing is a keyword match on the query text (documented in the
 * empty state's example prompts and frontend/README.md):
 *   deposit/landlord/tenant/rent            → Maharashtra security-deposit answer
 *   refund/defect/consumer/product/online   → Karnataka consumer-protection answer
 *   criminal/arrest/summons/fir/divorce/... → escalation (out-of-scope areas)
 *   anything else                           → security-deposit answer (default)
 */

const MOCK_LATENCY_MS = 1400;

const ESCALATION_PATTERN =
  /\b(criminal|arrest|summons|fir|police|bail|divorce|custody|maintenance|visa|immigration|deport|tax|bankrupt|insolven)\w*/i;
const REFUND_PATTERN =
  /\b(refund|defect|consumer|product|purchase|e-?commerce|online|order|seller)\w*/i;
const DEPOSIT_PATTERN = /\b(deposit|landlord|tenant|rent|lease|flat)\w*/i;

export function pickMockAnswer(query: string): AnswerObject {
  if (ESCALATION_PATTERN.test(query)) return escalationAnswer;
  if (REFUND_PATTERN.test(query)) return refundAnswer;
  if (DEPOSIT_PATTERN.test(query)) return depositAnswer;
  return depositAnswer;
}

export function fetchMockAnswer(query: string): Promise<AnswerObject> {
  return new Promise((resolve) => {
    setTimeout(() => resolve(pickMockAnswer(query)), MOCK_LATENCY_MS);
  });
}
