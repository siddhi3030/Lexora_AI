import type { LexoraAnswer } from '../types/answer';
import { detectState } from './indianStates';
import { depositAnswer, escalationAnswer, refundAnswer } from './mockAnswers';

/**
 * Phase 2/3 stand-in for the real backend. Phase 9 replaces the fetch body;
 * the exported signatures are the part that must not change.
 *
 * Scenario routing is a keyword match on the query text (documented in
 * frontend/README.md):
 *   deposit/landlord/tenant/rent            → Maharashtra security-deposit answer (state-dependent)
 *   refund/defect/consumer/product/online   → consumer-protection answer (central law)
 *   criminal/arrest/summons/fir/divorce/... → escalation (out-of-scope areas)
 *   "fail" / "offline"                      → simulated network failure
 *   anything else                           → security-deposit answer (default)
 */

const MOCK_LATENCY_MS = 900; // matches the mockup's demo timing

type Scenario = 'deposit' | 'refund' | 'escalation';

const FAILURE_PATTERN = /\b(fail|offline)\w*/i;
const ESCALATION_PATTERN =
  /\b(criminal|arrest|summons|fir|police|bail|divorce|custody|maintenance|visa|immigration|deport|tax|bankrupt|insolven)\w*/i;
const REFUND_PATTERN =
  /\b(refund|defect|consumer|product|purchase|e-?commerce|online|order|seller)\w*/i;

function routeScenario(query: string): Scenario {
  if (ESCALATION_PATTERN.test(query)) return 'escalation';
  if (REFUND_PATTERN.test(query)) return 'refund';
  return 'deposit';
}

/** Scenarios whose answers hinge on state law (mock stand-in for real jurisdiction logic). */
const STATE_DEPENDENT: Record<Scenario, boolean> = {
  deposit: true,
  refund: false,
  escalation: false,
};

export type QueryPlan =
  { kind: 'ready'; state: string | null } | { kind: 'needs_state' } | { kind: 'will_fail' };

/**
 * Pre-flight: decides whether the query can be answered directly or the
 * state picker must run first. Mock logic — a recognizable state/city name
 * counts as "state is clear".
 */
export function planQuery(query: string): QueryPlan {
  if (FAILURE_PATTERN.test(query)) return { kind: 'will_fail' };
  const scenario = routeScenario(query);
  const state = detectState(query);
  if (STATE_DEPENDENT[scenario] && !state) return { kind: 'needs_state' };
  return { kind: 'ready', state };
}

function pickAnswer(query: string): LexoraAnswer {
  const scenario = routeScenario(query);
  if (scenario === 'escalation') return escalationAnswer;
  if (scenario === 'refund') return refundAnswer;
  return depositAnswer;
}

export function fetchMockAnswer(query: string, stateOverride?: string): Promise<LexoraAnswer> {
  return new Promise((resolve, reject) => {
    setTimeout(() => {
      if (FAILURE_PATTERN.test(query)) {
        reject(new Error('mock network failure'));
        return;
      }
      const base = pickAnswer(query);
      const state = stateOverride ?? detectState(query);
      if (state && state !== base.jurisdiction.state && base.escalation_required === false) {
        resolve({ ...base, jurisdiction: { ...base.jurisdiction, state } });
        return;
      }
      resolve(base);
    }, MOCK_LATENCY_MS);
  });
}
