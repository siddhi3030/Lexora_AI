import type { UserDocument } from '../types/user';
import { API_BASE_URL, parseJsonOrThrow } from './http';

/** Real backend documents client (Feature #5) — backend/app/routers/documents.py. */

export async function listDocuments(): Promise<UserDocument[]> {
  const response = await fetch(`${API_BASE_URL}/api/documents`, { credentials: 'include' });
  return parseJsonOrThrow<UserDocument[]>(response);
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
