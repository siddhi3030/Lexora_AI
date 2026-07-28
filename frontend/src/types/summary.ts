/** Feature #3. Mirrors backend/generation/summarize.py's DocumentSummary
 * exactly — a new, separate shape, not part of the StandardAnswer/
 * EscalationAnswer union, since this isn't a Q&A answer. */
export interface DocumentSummary {
  document_id: string;
  filename: string;
  summary: string;
  obligations: string[];
  deadlines: string[];
  risk_flags: string[];
  disclaimer: string;
}

/** Feature #7 (multi-document). Mirrors backend/app/routers/documents.py's
 * SummarizeBatchResponse — one DocumentSummary per requested document_id,
 * same order, each produced by the exact same summarize_document() call
 * Feature #3 uses. */
export interface SummarizeBatchResponse {
  summaries: DocumentSummary[];
}

/** Practical limit on N documents summarized together in one request —
 * must match backend/app/routers/documents.py's MAX_SUMMARIZE_BATCH
 * exactly, or the frontend would let a user select more than the server
 * will accept. Not fetched from the backend: this is a UI selection cap,
 * not data that can drift out of sync the way the coverage panel's Act
 * list could — a mismatch here just means a slightly-too-permissive
 * checkbox limit, caught immediately by the batch request's own 422. */
export const MAX_SUMMARIZE_BATCH = 5;
