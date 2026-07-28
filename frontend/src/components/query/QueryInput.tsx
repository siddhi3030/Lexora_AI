import { useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import styles from './QueryInput.module.css';

interface QueryInputProps {
  value: string;
  onChange: (value: string) => void;
  onSubmit: () => void;
  loading: boolean;
  /** Feature #5: only rendered when the caller passes a logged-in user. */
  showPersonalDocsToggle?: boolean;
  includePersonalDocuments?: boolean;
  onIncludePersonalDocumentsChange?: (value: boolean) => void;
}

export function QueryInput({
  value,
  onChange,
  onSubmit,
  loading,
  showPersonalDocsToggle = false,
  includePersonalDocuments = false,
  onIncludePersonalDocumentsChange,
}: QueryInputProps) {
  const { t } = useTranslation();
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const canSubmit = !loading && value.trim().length > 0;

  useEffect(() => {
    const textarea = textareaRef.current;
    if (!textarea) return;
    textarea.style.height = 'auto';
    textarea.style.height = `${Math.max(textarea.scrollHeight, 152)}px`;
  }, [value]);

  return (
    <form
      className={styles.card}
      onSubmit={(e) => {
        e.preventDefault();
        if (canSubmit) onSubmit();
      }}
    >
      <label className={styles.label} htmlFor="query">
        {t('query.label')}
      </label>
      <textarea
        id="query"
        ref={textareaRef}
        className={styles.textarea}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={t('query.placeholder')}
        rows={3}
        disabled={loading}
      />
      {showPersonalDocsToggle && (
        <label className={styles.toggleRow}>
          <input
            type="checkbox"
            checked={includePersonalDocuments}
            onChange={(e) => onIncludePersonalDocumentsChange?.(e.target.checked)}
            disabled={loading}
          />
          {t('query.includePersonalDocuments')}
        </label>
      )}
      <div className={styles.footer}>
        <span className={styles.hint}>{t('query.hint')}</span>
        <button className={styles.primary} type="submit" disabled={!canSubmit}>
          {loading ? (
            <>
              <span className={styles.buttonSpinner} aria-hidden="true" />
              {t('query.analyzing')}
            </>
          ) : (
            t('query.submit')
          )}
        </button>
      </div>
    </form>
  );
}
