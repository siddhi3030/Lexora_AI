/**
 * TypeScript mirror of the Lexora answer-object contract in
 * docs/project-context/04_ANSWER_SCHEMA_AND_PROMPTS.md (updated 2026-07-11:
 * SourceKind enum + escalation discriminated union are now locked).
 *
 * Field names are snake_case on purpose: this is the exact JSON shape the
 * Phase 7 backend must produce and Phase 9 integration will fetch. Do not
 * rename fields to camelCase — this file IS the contract; the interfaces
 * below match the schema doc's TypeScript block verbatim.
 */

export type JurisdictionConfidence = 'high' | 'medium' | 'low';

/**
 * Tiers per docs/project-context/03_INDIA_SOURCE_MAP.md. UI obligation from
 * the schema doc: `secondary_commentary` must be visibly labeled as
 * secondary — never presented as equivalent to tier-1/2 official sources.
 *
 * `user_document` (Feature #5: user accounts + personal-document RAG) is a
 * document the user themselves uploaded — not an official source at all.
 * Gets an even more explicit "not verified law" treatment than
 * `secondary_commentary` — see components/answer/SourceCard.tsx.
 */
export type SourceKind =
  | 'statute'
  | 'case_law'
  | 'gazette_notification'
  | 'agency_guidance'
  | 'secondary_commentary'
  | 'user_document';

export interface Jurisdiction {
  country: string;
  /** null if not yet confirmed (e.g. before the state-capture step) */
  state: string | null;
  forum: string | null;
  confidence: JurisdictionConfidence;
}

export interface Source {
  source_id: string;
  kind: SourceKind;
  title: string;
  publisher: string;
  url: string;
  quoted_passage: string;
}

export interface BaseAnswer {
  answer_id: string;
  jurisdiction: Jurisdiction;
  issue_tags: string[];
}

export interface StandardAnswer extends BaseAnswer {
  escalation_required: false;
  answer_type: 'legal_information';
  summary: string;
  sources: Source[];
  limitations: string[];
  next_steps: string[];
  risk_level: 'low' | 'medium';
}

export type EscalationReason =
  | 'out_of_scope_practice_area'
  | 'imminent_deadline_or_harm'
  | 'criminal_exposure'
  | 'insufficient_information';

export interface EscalationResource {
  name: string;
  type: 'legal_aid' | 'licensed_counsel_referral' | 'emergency';
  contact?: string;
  note?: string;
}

/**
 * escalation_required is a discriminant, not a flag: no substantive answer
 * content exists on this variant at all (no summary/sources/next_steps).
 */
export interface EscalationAnswer extends BaseAnswer {
  escalation_required: true;
  risk_level: 'high';
  escalation: {
    reason: EscalationReason;
    /** consumer-facing explanation, written in the escalation UI's voice */
    message: string;
    resources: EscalationResource[];
  };
}

export type LexoraAnswer = StandardAnswer | EscalationAnswer;

/**
 * Backend-internal response wrapper (04_ANSWER_SCHEMA_AND_PROMPTS.md's
 * "GenerationOutcome wrapper" addendum, Python source of truth in
 * generation/schema_models.py) — not a change to LexoraAnswer itself.
 * `needs_state` and `abstained` carry no `answer`; the API always includes
 * all three fields (nulling the unused ones) since it's a plain Pydantic
 * model, not a discriminated union at the wire level — narrow on `kind`.
 */
export type AbstainReason =
  'insufficient_retrieval_confidence' | 'no_candidates_retrieved' | 'citation_verification_failed';

export type GenerationOutcome =
  | { kind: 'needs_state'; abstain_reason: null; answer: null }
  | { kind: 'abstained'; abstain_reason: AbstainReason; answer: null }
  | { kind: 'answer'; abstain_reason: null; answer: LexoraAnswer };
