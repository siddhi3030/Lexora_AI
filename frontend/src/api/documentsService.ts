import type { ConsentStatus } from '../types/consent';
import type { DocumentComparison } from '../types/comparison';
import type { DocumentSummary, SummarizeBatchResponse } from '../types/summary';
import type { UserDocument } from '../types/user';
import { API_BASE_URL, parseJsonOrThrow } from './http';

/** Real backend documents client (Feature #5) — backend/app/routers/documents.py.
 * summarizeDocument (Feature #3), summarizeDocuments/compareDocuments
 * (Features #7/#6), and the consent-status pair (Part A) all live here
 * too, not separate service files — they're actions/state on the same
 * document-storage resource, not a new one. */

export async function listDocuments(): Promise<UserDocument[]> {
  const response = await fetch(`${API_BASE_URL}/api/documents`, { credentials: 'include' });
  return parseJsonOrThrow<UserDocument[]>(response);
}

export async function getConsentStatus(): Promise<ConsentStatus> {
  const response = await fetch(`${API_BASE_URL}/api/documents/consent`, {
    credentials: 'include',
  });
  return parseJsonOrThrow<ConsentStatus>(response);
}

export async function confirmConsent(): Promise<ConsentStatus> {
  const response = await fetch(`${API_BASE_URL}/api/documents/consent`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ consent_confirmed: true }),
  });
  return parseJsonOrThrow<ConsentStatus>(response);
}

export async function uploadDocument(
  file: File,
  documentConsentConfirmed: boolean,
): Promise<UserDocument> {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('document_consent_confirmed', String(documentConsentConfirmed));
  const response = await fetch(`${API_BASE_URL}/api/documents`, {
    method: 'POST',
    credentials: 'include',
    body: formData,
  });
  return parseJsonOrThrow<UserDocument>(response);
}

export async function deleteDocument(documentId: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/documents/${documentId}`, {
    method: 'DELETE',
    credentials: 'include',
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(typeof body?.detail === 'string' ? body.detail : 'Failed to delete document.');
  }
}

export async function summarizeDocument(documentId: string): Promise<DocumentSummary> {
  const response = await fetch(`${API_BASE_URL}/api/documents/${documentId}/summarize`, {
    method: 'POST',
    credentials: 'include',
  });
  return parseJsonOrThrow<DocumentSummary>(response);
}

export async function summarizeDocuments(documentIds: string[]): Promise<SummarizeBatchResponse> {
  const response = await fetch(`${API_BASE_URL}/api/documents/summarize`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ document_ids: documentIds }),
  });
  return parseJsonOrThrow<SummarizeBatchResponse>(response);
}

export async function compareDocuments(
  documentIdA: string,
  documentIdB: string,
): Promise<DocumentComparison> {
  const response = await fetch(`${API_BASE_URL}/api/documents/compare`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ document_id_a: documentIdA, document_id_b: documentIdB }),
  });
  return parseJsonOrThrow<DocumentComparison>(response);
}
