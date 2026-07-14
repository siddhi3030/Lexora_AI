import { useEffect, useRef, useState, type FormEvent } from 'react';
import { deleteDocument, listDocuments, uploadDocument } from '../../api/documentsService';
import { useAuth } from '../../contexts/useAuth';
import type { UserDocument } from '../../types/user';
import styles from './DocumentsModal.module.css';

/**
 * "My documents" — upload (with the itemized DPDP consent checkbox on a
 * first upload, accounts/consent.py) + list + delete. Same overlay+dialog
 * pattern as AuthModal/DraftLetterModal/ConsentNotice.
 */
export function DocumentsModal({ onClose }: { onClose: () => void }) {
  const { user, refresh } = useAuth();
  const [documents, setDocuments] = useState<UserDocument[]>([]);
  const [loadingList, setLoadingList] = useState(true);
  const [file, setFile] = useState<File | null>(null);
  const [consentChecked, setConsentChecked] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const closeRef = useRef<HTMLButtonElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const needsConsent = !user?.document_llm_consent_given;

  const load = async () => {
    setLoadingList(true);
    try {
      setDocuments(await listDocuments());
    } finally {
      setLoadingList(false);
    }
  };

  useEffect(() => {
    let ignore = false;
    listDocuments()
      .then((docs) => {
        if (!ignore) setDocuments(docs);
      })
      .finally(() => {
        if (!ignore) setLoadingList(false);
      });
    closeRef.current?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', onKey);
    return () => {
      ignore = true;
      document.removeEventListener('keydown', onKey);
    };
  }, [onClose]);

  const handleUpload = async (e: FormEvent) => {
    e.preventDefault();
    if (!file) return;
    if (needsConsent && !consentChecked) {
      setError('Please confirm the consent checkbox before uploading.');
      return;
    }
    setError(null);
    setUploading(true);
    try {
      await uploadDocument(file, consentChecked || !needsConsent);
      setFile(null);
      if (fileInputRef.current) fileInputRef.current.value = '';
      setConsentChecked(false);
      await load();
      await refresh(); // picks up document_llm_consent_given flipping to true
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed.');
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (documentId: string) => {
    await deleteDocument(documentId);
    await load();
  };

  return (
    <div className={styles.overlay} onClick={onClose}>
      <div
        className={styles.dialog}
        role="dialog"
        aria-modal="true"
        aria-labelledby="documents-title"
        onClick={(e) => e.stopPropagation()}
      >
        <h2 className={styles.heading} id="documents-title">
          My documents
        </h2>
        <p className={styles.subheading}>
          Upload your own documents (PDF or plain text, up to 10MB) so Lexora can reference them
          alongside official sources when relevant to a question you ask — never presented as
          official law. See the "include my documents" option on the question form.
        </p>

        <form className={styles.uploadForm} onSubmit={(e) => void handleUpload(e)}>
          <input
            ref={fileInputRef}
            className={styles.fileInput}
            type="file"
            accept=".pdf,.txt,application/pdf,text/plain"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          />
          {needsConsent && (
            <label className={styles.consentLabel}>
              <input
                type="checkbox"
                checked={consentChecked}
                onChange={(e) => setConsentChecked(e.target.checked)}
              />
              Documents I upload may be sent to a third-party AI provider (Google Gemini, or Groq)
              when relevant to a question I ask.
            </label>
          )}
          {error && (
            <p className={styles.error} role="alert">
              {error}
            </p>
          )}
          <button className={styles.primary} type="submit" disabled={!file || uploading}>
            {uploading ? 'Uploading…' : 'Upload'}
          </button>
        </form>

        <span className={styles.sectionLabel}>Your documents</span>
        {loadingList ? (
          <p className={styles.empty}>Loading…</p>
        ) : documents.length === 0 ? (
          <p className={styles.empty}>No documents uploaded yet.</p>
        ) : (
          <ul className={styles.list}>
            {documents.map((doc) => (
              <li key={doc.document_id} className={styles.item}>
                <span className={styles.filename}>{doc.filename}</span>
                <button
                  className={styles.delete}
                  type="button"
                  onClick={() => void handleDelete(doc.document_id)}
                >
                  Delete
                </button>
              </li>
            ))}
          </ul>
        )}

        <div className={styles.actions}>
          <button className={styles.secondary} type="button" onClick={onClose} ref={closeRef}>
            Close
          </button>
        </div>
      </div>
    </div>
  );
}
