/**
 * Feature #5 (user accounts + personal-document RAG). Mirrors
 * backend/app/routers/auth.py's `UserResponse` and
 * backend/app/routers/documents.py's `DocumentResponse` — snake_case on
 * purpose, matching this project's existing answer.ts convention of
 * mirroring the backend's real JSON field names rather than camelCasing.
 */

export interface User {
  user_id: string;
  email: string;
  /** Whether this account has already confirmed the document-upload
   * consent (accounts/consent.py) — false means the upload UI must show
   * the itemized checkbox before a first upload can proceed. */
  document_llm_consent_given: boolean;
}

export interface UserDocument {
  document_id: string;
  filename: string;
  content_type: string;
  size_bytes: number;
  is_parse_complete: boolean;
  uploaded_at: string;
}
