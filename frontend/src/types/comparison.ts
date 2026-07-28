/** Feature #6. Mirrors backend/generation/compare.py's DocumentComparison
 * exactly — a new, separate shape, not part of the StandardAnswer/
 * EscalationAnswer union or DocumentSummary. */
export interface DocumentComparison {
  document_a_id: string;
  document_a_filename: string;
  document_b_id: string;
  document_b_filename: string;
  comparison_summary: string;
  only_in_a: string[];
  only_in_b: string[];
  changed: string[];
  risk_shifts: string[];
  disclaimer: string;
}
