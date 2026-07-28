import { useRef, useState, type DragEvent } from 'react';
import { useTranslation } from 'react-i18next';
import styles from './DocumentScanUpload.module.css';

const ACCEPTED_TYPES = ['application/pdf', 'image/jpeg', 'image/png', 'image/webp'];

function formatBytes(bytes: number) {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

/**
 * Upload gate for Document Scan & Risk Flagging — PDF or a photo of a
 * notice (the common real-world case, per the feature's own goal). The
 * plain file input's `capture="environment"` hints mobile browsers to
 * offer the rear camera directly rather than only a file picker; desktop
 * browsers ignore it and just show the picker, so one input serves both
 * "upload a PDF" and "take a photo" without a second control.
 */
export function DocumentScanUpload({
  onSubmit,
  loading,
}: {
  onSubmit: (file: File) => void;
  loading: boolean;
}) {
  const { t } = useTranslation();
  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const chooseFile = (candidate: File | null | undefined) => {
    if (!candidate) return;
    if (!ACCEPTED_TYPES.includes(candidate.type)) {
      setError(t('scan.fileTypeError'));
      return;
    }
    if (candidate.size > 10 * 1024 * 1024) {
      setError(t('scan.fileSizeError'));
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

  return (
    <form
      className={styles.card}
      onSubmit={(e) => {
        e.preventDefault();
        if (file) onSubmit(file);
      }}
    >
      <p className={styles.label}>{t('scan.uploadLabel')}</p>
      <input
        ref={fileInputRef}
        className={styles.fileInput}
        type="file"
        accept=".pdf,.jpg,.jpeg,.png,.webp,application/pdf,image/jpeg,image/png,image/webp"
        capture="environment"
        onChange={(e) => chooseFile(e.target.files?.[0])}
        disabled={loading}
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
        <p>{t('scan.dropHere')}</p>
        <span>{t('scan.or')}</span>
        <button
          className={styles.browse}
          type="button"
          onClick={() => fileInputRef.current?.click()}
          disabled={loading}
        >
          {t('scan.chooseOrPhoto')}
        </button>
        <small>{t('scan.uploadHint')}</small>
      </div>
      {file && (
        <div className={styles.pendingFile}>
          <span className={styles.fileIcon} aria-hidden="true">
            FILE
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
      <button className={styles.primary} type="submit" disabled={!file || loading}>
        {loading ? t('scan.scanning') : t('scan.submit')}
      </button>
    </form>
  );
}
