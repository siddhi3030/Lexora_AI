/** Part A. Mirrors backend/app/routers/documents.py's ConsentStatusResponse.
 * consent_copy is fetched, never hardcoded here — the same "don't let two
 * copies of the same fact drift apart" reasoning as the coverage panel
 * (Feature: data-driven coverage). */
export interface ConsentStatus {
  consent_current: boolean;
  consent_copy: string;
  consent_version: number;
}
