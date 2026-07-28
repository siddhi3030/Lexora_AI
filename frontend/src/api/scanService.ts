import type { LanguageCode } from '../i18n/languagePreference';
import type { GenerationOutcome } from '../types/answer';
import { API_BASE_URL, parseJsonOrThrow } from './http';

/**
 * Document Scan & Risk Flagging client — backend/app/routers/scan.py's
 * POST /api/scan-document. Deliberately not built on documentsService.ts:
 * that client's upload/summarize/compare functions all require a logged-in
 * session (Feature #5's persistent storage); this feature is anonymous and
 * ephemeral by design, so `credentials: 'include'` isn't even needed here
 * (no session cookie is read by the backend route) — kept out on purpose
 * rather than harmlessly included, so this client can't be mistaken for a
 * Feature #5 call by a future reader.
 */

export interface ScanDocumentOptions {
  consentConfirmed: boolean;
  stateOverride?: string;
  preferredLanguage?: LanguageCode;
}

export async function scanDocument(
  file: File,
  { consentConfirmed, stateOverride, preferredLanguage }: ScanDocumentOptions,
): Promise<GenerationOutcome> {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('consent_confirmed', String(consentConfirmed));
  if (stateOverride) formData.append('state_override', stateOverride);
  if (preferredLanguage) formData.append('preferred_language', preferredLanguage);

  const response = await fetch(`${API_BASE_URL}/api/scan-document`, {
    method: 'POST',
    body: formData,
  });

  return parseJsonOrThrow<GenerationOutcome>(response);
}
