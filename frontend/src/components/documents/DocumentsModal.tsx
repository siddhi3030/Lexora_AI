import { useEffect, useRef, useState, type DragEvent, type FormEvent } from 'react';
import { useTranslation } from 'react-i18next';
import {
  compareDocuments,
  confirmConsent,
  deleteDocument,
  getConsentStatus,
  listDocuments,
  summarizeDocument,
  summarizeDocuments,
  uploadDocument,
} from '../../api/documentsService';
import { useAuth } from '../../contexts/useAuth';
import type { DocumentComparison } from '../../types/comparison';
import type { ConsentStatus } from '../../types/consent';
import { MAX_SUMMARIZE_BATCH, type DocumentSummary } from '../../types/summary';
import type { UserDocument } from '../../types/user';
import { ComparisonModal } from './ComparisonModal';
import { DocumentSummaryModal } from './DocumentSummaryModal';
import { MultiSummaryModal } from './MultiSummaryModal';
import styles from './DocumentsModal.module.css';

function formatBytes(bytes: number) {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formatUploadDate(value: string) {
  return new Intl.DateTimeFormat(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  }).format(new Date(value));
}

/**
 * "My documents" — upload + list + delete + summarize, gated by the
 * itemized DPDP consent notice (Part A, accounts/consent.py). The
 * consent copy itself is fetched from GET /api/documents/consent, never
 * hardcoded here — the backend is the single source of truth for what
 * the current consent version actually says, same reasoning as the
 * data-driven coverage panel. This means the consent copy itself is
 * still English-only (Phase A didn't extend backend-authored,
 * DB-versioned consent text to Hindi — only this modal's own static UI
 * chrome around it is localized). One consent banner, shown whenever the
 * account's stored consent isn't current (never given, OR given for an
 * older version than CURRENT_DOCUMENT_CONSENT_VERSION) — covers both a
 * brand-new account and an existing one re-confirming after the copy
 * changed, without a second consent mechanism. Same overlay+dialog
 * pattern as AuthModal/DraftLetterModal/ConsentNotice.
 */
export function DocumentsModal({ onClose }: { onClose: () => void }) {
  const { t } = useTranslation();
  const { refresh } = useAuth();
  const [documents, setDocuments] = useState<UserDocument[]>([]);
  const [loadingList, setLoadingList] = useState(true);
  const [consentStatus, setConsentStatus] = useState<ConsentStatus | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [consentChecked, setConsentChecked] = useState(false);
  const [confirmingConsent, setConfirmingConsent] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [summarizingId, setSummarizingId] = useState<string | null>(null);
  const [summary, setSummary] = useState<DocumentSummary | null>(null);
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());
  const [summarizingBatch, setSummarizingBatch] = useState(false);
  const [multiSummary, setMultiSummary] = useState<DocumentSummary[] | null>(null);
  const [comparing, setComparing] = useState(false);
  const [comparison, setComparison] = useState<DocumentComparison | null>(null);
  const closeRef = useRef<HTMLButtonElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const needsConsent = consentStatus ? !consentStatus.consent_current : false;

  const chooseFile = (candidate: File | null | undefined) => {
    if (!candidate) return;
    const accepted = ['application/pdf', 'text/plain'];
    if (!accepted.includes(candidate.type)) {
      setError(t('documents.chooseFileError'));
      return;
    }
    setError(null);
    setFile(candidate);
  };

  const handleDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setDragging(false);
    chooseFile(event.dataTransfer.files[0]);
  };

  const load = async () => {
    setLoadingList(true);
    try {
      setDocuments(await listDocuments());
    } finally {
      setLoadingList(false);
    }
  };

  const loadConsentStatus = async () => {
    setConsentStatus(await getConsentStatus());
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
    getConsentStatus().then((status) => {
      if (!ignore) setConsentStatus(status);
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

  const handleConfirmConsent = async () => {
    if (!consentChecked) {
      setError(t('documents.confirmConsentCheckboxError'));
      return;
    }
    setError(null);
    setConfirmingConsent(true);
    try {
      setConsentStatus(await confirmConsent());
      setConsentChecked(false);
      await refresh(); // picks up document_llm_consent_given flipping to true
    } catch (err) {
      setError(err instanceof Error ? err.message : t('documents.genericConfirmConsentError'));
    } finally {
      setConfirmingConsent(false);
    }
  };

  const handleUpload = async (e: FormEvent) => {
    e.preventDefault();
    if (!file) return;
    if (needsConsent && !consentChecked) {
      setError(t('documents.confirmConsentBeforeUploadError'));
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
      await loadConsentStatus();
      await refresh(); // picks up document_llm_consent_given flipping to true
    } catch (err) {
      setError(err instanceof Error ? err.message : t('documents.uploadError'));
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (documentId: string) => {
    await deleteDocument(documentId);
    setSelectedIds((prev) => {
      const next = new Set(prev);
      next.delete(documentId);
      return next;
    });
    await load();
  };

  const handleSummarize = async (documentId: string) => {
    setError(null);
    setSummarizingId(documentId);
    try {
      setSummary(await summarizeDocument(documentId));
    } catch (err) {
      setError(err instanceof Error ? err.message : t('documents.summarizationError'));
      // A 403 here can mean consent went stale between opening this modal
      // and clicking Summarize (e.g. another tab) — re-check so the
      // banner reappears with accurate state rather than a dead-end error.
      await loadConsentStatus();
    } finally {
      setSummarizingId(null);
    }
  };

  const toggleSelected = (documentId: string) => {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (next.has(documentId)) {
        next.delete(documentId);
      } else {
        next.add(documentId);
      }
      return next;
    });
  };

  const handleSummarizeSelected = async () => {
    setError(null);
    setSummarizingBatch(true);
    try {
      const { summaries } = await summarizeDocuments([...selectedIds]);
      setMultiSummary(summaries);
    } catch (err) {
      setError(err instanceof Error ? err.message : t('documents.summarizationError'));
      await loadConsentStatus();
    } finally {
      setSummarizingBatch(false);
    }
  };

  const handleCompareSelected = async () => {
    const [idA, idB] = [...selectedIds];
    if (!idA || !idB) return;
    setError(null);
    setComparing(true);
    try {
      setComparison(await compareDocuments(idA, idB));
    } catch (err) {
      setError(err instanceof Error ? err.message : t('documents.comparisonError'));
      await loadConsentStatus();
    } finally {
      setComparing(false);
    }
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
          {t('documents.myDocumentsTitle')}
        </h2>
        <p className={styles.subheading}>{t('documents.subheading')}</p>

        {needsConsent && consentStatus && (
          <div className={styles.consentBanner}>
            <label className={styles.consentLabel}>
              <input
                type="checkbox"
                checked={consentChecked}
                onChange={(e) => setConsentChecked(e.target.checked)}
              />
              {consentStatus.consent_copy}
            </label>
            <button
              className={styles.consentConfirm}
              type="button"
              disabled={!consentChecked || confirmingConsent}
              onClick={() => void handleConfirmConsent()}
            >
              {confirmingConsent ? t('documents.confirming') : t('documents.consentConfirm')}
            </button>
          </div>
        )}

        <form className={styles.uploadForm} onSubmit={(e) => void handleUpload(e)}>
          <input
            ref={fileInputRef}
            className={styles.fileInput}
            type="file"
            accept=".pdf,.txt,application/pdf,text/plain"
            onChange={(e) => chooseFile(e.target.files?.[0])}
          />
          <div
            className={`${styles.dropZone} ${dragging ? styles.dropZoneActive : ''}`}
            onDragEnter={(event) => {
              event.preventDefault();
              setDragging(true);
            }}
            onDragOver={(event) => event.preventDefault()}
            onDragLeave={() => setDragging(false)}
            onDrop={handleDrop}
          >
            <span className={styles.dropIcon} aria-hidden="true">
              ⌁
            </span>
            <p>{t('documents.dropHere')}</p>
            <span>{t('documents.or')}</span>
            <button
              className={styles.browse}
              type="button"
              onClick={() => fileInputRef.current?.click()}
            >
              {t('documents.browse')}
            </button>
            <small>{t('documents.uploadHint')}</small>
          </div>
          {file && (
            <div className={styles.pendingFile}>
              <span className={styles.fileIcon} aria-hidden="true">
                PDF
              </span>
              <span>{file.name}</span>
              <small>{formatBytes(file.size)}</small>
            </div>
          )}
          {error && (
            <p className={styles.error} role="alert">
              {error}
            </p>
          )}
          <button className={styles.primary} type="submit" disabled={!file || uploading}>
            {uploading ? t('documents.uploading') : t('documents.upload')}
          </button>
        </form>

        <span className={styles.sectionLabel}>{t('documents.yourDocuments')}</span>
        {loadingList ? (
          <p className={styles.empty}>{t('documents.loadingList')}</p>
        ) : documents.length === 0 ? (
          <div className={styles.emptyState}>
            <span aria-hidden="true">▣</span>
            <p>{t('documents.noDocuments')}</p>
            <small>{t('documents.noDocumentsHint')}</small>
            <button
              className={styles.secondary}
              type="button"
              onClick={() => fileInputRef.current?.click()}
            >
              {t('documents.uploadDocument')}
            </button>
          </div>
        ) : (
          <ul className={styles.list}>
            {documents.map((doc) => (
              <li key={doc.document_id} className={styles.item}>
                <label className={styles.selectLabel}>
                  <input
                    type="checkbox"
                    checked={selectedIds.has(doc.document_id)}
                    onChange={() => toggleSelected(doc.document_id)}
                  />
                  <span className={styles.fileIcon} aria-hidden="true">
                    PDF
                  </span>
                  <span className={styles.fileDetails}>
                    <span className={styles.filename} title={doc.filename}>
                      {doc.filename}
                    </span>
                    <span className={styles.fileMeta}>
                      {formatUploadDate(doc.uploaded_at)} · {formatBytes(doc.size_bytes)}
                    </span>
                  </span>
                </label>
                <div className={styles.itemActions}>
                  <button
                    className={styles.summarize}
                    type="button"
                    disabled={summarizingId === doc.document_id}
                    onClick={() => void handleSummarize(doc.document_id)}
                  >
                    {summarizingId === doc.document_id
                      ? t('documents.summarizing')
                      : t('documents.summarize')}
                  </button>
                  <button
                    className={styles.delete}
                    type="button"
                    onClick={() => void handleDelete(doc.document_id)}
                  >
                    {t('documents.delete')}
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}

        {documents.length > 1 && (
          <div className={styles.selectionActions}>
            <p className={styles.selectionHint}>
              {selectedIds.size === 0
                ? t('documents.selectionHint', { max: MAX_SUMMARIZE_BATCH })
                : t('documents.selectionCount', { count: selectedIds.size })}
            </p>
            <div className={styles.selectionButtons}>
              <button
                className={styles.secondary}
                type="button"
                disabled={
                  selectedIds.size < 2 || selectedIds.size > MAX_SUMMARIZE_BATCH || summarizingBatch
                }
                onClick={() => void handleSummarizeSelected()}
              >
                {summarizingBatch
                  ? t('documents.summarizing')
                  : t('documents.summarizeSelected', { count: selectedIds.size })}
              </button>
              <button
                className={styles.secondary}
                type="button"
                disabled={selectedIds.size !== 2 || comparing}
                onClick={() => void handleCompareSelected()}
              >
                {comparing ? t('documents.comparing') : t('documents.compareSelected')}
              </button>
            </div>
          </div>
        )}

        <div className={styles.actions}>
          <button className={styles.secondary} type="button" onClick={onClose} ref={closeRef}>
            {t('documents.close')}
          </button>
        </div>
      </div>
      {summary && <DocumentSummaryModal summary={summary} onClose={() => setSummary(null)} />}
      {multiSummary && (
        <MultiSummaryModal summaries={multiSummary} onClose={() => setMultiSummary(null)} />
      )}
      {comparison && (
        <ComparisonModal comparison={comparison} onClose={() => setComparison(null)} />
      )}
    </div>
  );
}
