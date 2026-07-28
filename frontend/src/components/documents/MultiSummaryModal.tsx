import { useTranslation } from 'react-i18next';
import type { DocumentSummary } from '../../types/summary';
import styles from './MultiSummaryModal.module.css';

/**
 * Feature #7 result view — one stacked block per document, each using the
 * same visual pieces as DocumentSummaryModal (Feature #3): no verified-seal
 * icon anywhere, one disclaimer near the top (it's the same disclaimer
 * text for every document, so it's shown once, not repeated per block).
 */
function SummaryBlock({ summary }: { summary: DocumentSummary }) {
  const { t } = useTranslation();
  const fields: Array<{
    key: 'obligations' | 'deadlines' | 'risk_flags';
    label: string;
  }> = [
    { key: 'obligations', label: t('documents.obligations') },
    { key: 'deadlines', label: t('documents.deadlines') },
    { key: 'risk_flags', label: t('documents.riskFlags') },
  ];
  return (
    <div className={styles.block}>
      <div className={styles.docRow}>
        <svg
          className={styles.docIcon}
          width="20"
          height="20"
          viewBox="0 0 22 22"
          fill="none"
          role="img"
          aria-label={t('documents.userDocumentIconLabel')}
        >
          <path
            d="M6 3h7l4 4v12a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1Z"
            stroke="currentColor"
            strokeWidth="1.3"
            strokeLinejoin="round"
          />
          <path d="M13 3v4h4" stroke="currentColor" strokeWidth="1.3" strokeLinejoin="round" />
          <path
            d="M7.5 12h7M7.5 15h7"
            stroke="currentColor"
            strokeWidth="1.1"
            strokeLinecap="round"
          />
        </svg>
        <p className={styles.filename}>{summary.filename}</p>
      </div>
      <p className={styles.summaryText}>{summary.summary}</p>
      {fields.map(({ key, label }) => (
        <div key={key} className={styles.section}>
          <p className={styles.sectionLabel}>{label}</p>
          {summary[key].length > 0 ? (
            <ul className={styles.list}>
              {summary[key].map((item, i) => (
                <li key={i}>{item}</li>
              ))}
            </ul>
          ) : (
            <p className={styles.empty}>{t('documents.noneIdentified')}</p>
          )}
        </div>
      ))}
    </div>
  );
}

export function MultiSummaryModal({
  summaries,
  onClose,
}: {
  summaries: DocumentSummary[];
  onClose: () => void;
}) {
  const { t } = useTranslation();
  return (
    <div
      className={styles.overlay}
      onClick={(e) => {
        // See DocumentSummaryModal.tsx — same nested-overlay bubbling fix.
        e.stopPropagation();
        onClose();
      }}
    >
      <div
        className={styles.dialog}
        role="dialog"
        aria-modal="true"
        aria-labelledby="multi-summary-title"
        onClick={(e) => e.stopPropagation()}
      >
        <h2 className={styles.heading} id="multi-summary-title">
          {t('documents.multiSummaryTitle', { count: summaries.length })}
        </h2>
        <p className={styles.tag}>{t('documents.userDocumentsTag')}</p>

        {summaries.length > 0 && (
          <p className={styles.disclaimer} role="note">
            {summaries[0].disclaimer}
          </p>
        )}

        {summaries.map((summary) => (
          <SummaryBlock key={summary.document_id} summary={summary} />
        ))}

        <div className={styles.actions}>
          <button className={styles.secondary} type="button" onClick={onClose}>
            {t('documents.close')}
          </button>
        </div>
      </div>
    </div>
  );
}
