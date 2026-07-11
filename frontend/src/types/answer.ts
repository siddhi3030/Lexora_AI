/**
 * TypeScript mirror of the Lexora answer-object contract in
 * docs/project-context/04_ANSWER_SCHEMA_AND_PROMPTS.md.
 *
 * Field names are snake_case on purpose: this is the exact JSON shape the
 * Phase 7 backend must produce and Phase 9 integration will fetch. Do not
 * rename fields to camelCase — this file IS the contract.
 */

export type JurisdictionConfidence = 'high' | 'medium' | 'low';

export type RiskLevel = 'low' | 'medium' | 'high';

/** v1 scope is India-only (project non-negotiable). Widening this is a scope decision, not a refactor. */
export type Country = 'IN';

/**
 * 'legal_information' is the only value documented in the schema.
 * High-risk escalation reuses the same object shape with
 * escalation_required: true (see disclaimer tiering in the schema doc).
 */
export type AnswerType = 'legal_information';

/**
 * 'statute' is the schema's documented example value; the rest follow the
 * official-source hierarchy in docs/project-context/03_INDIA_SOURCE_MAP.md.
 * Confirm this enum against the backend's structured-output contract in Phase 7.
 */
export type SourceKind = 'statute' | 'judgment' | 'gazette_notification' | 'agency_guidance';

export interface Jurisdiction {
  country: Country;
  /** Required, never optional — central/state split means "India" alone can't answer most in-scope questions. */
  state: string;
  forum: string;
  confidence: JurisdictionConfidence;
}

export interface AnswerSource {
  source_id: string;
  kind: SourceKind;
  title: string;
  publisher: string;
  url: string;
  quoted_passage: string;
}

export interface AnswerObject {
  answer_id: string;
  jurisdiction: Jurisdiction;
  answer_type: AnswerType;
  issue_tags: string[];
  summary: string;
  sources: AnswerSource[];
  limitations: string[];
  next_steps: string[];
  risk_level: RiskLevel;
  escalation_required: boolean;
}
