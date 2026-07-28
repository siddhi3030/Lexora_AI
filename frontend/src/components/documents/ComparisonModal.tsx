import { useTranslation } from 'react-i18next';
import type { DocumentComparison } from '../../types/comparison';
import styles from './ComparisonModal.module.css';

/**
 * Feature #6 result view — a clear delta list (what's only in A, only in
 * B, changed, and risk shifts), not a raw text diff. Same no-seal-icon
 * and visible-disclaimer rules as DocumentSummaryModal/MultiSummaryModal.
 * risk_shifts gets the app's existing risk color treatment (var(--risk)/
 * var(--risk-bg)) — the one section here that's specifically about
 * something getting riskier, not just different.
 */
function DeltaSection({
  label,
  items,
  empty,
  risk = false,
}: {
  label: string;
  items: string[];
  empty: string;
  risk?: boolean;
}) {
  return (
    <div className={styles.section}>
      <p className={styles.sectionLabel}>{label}</p>
      {items.length > 0 ? (
        <ul className={risk ? styles.riskList : styles.list}>
          {items.map((item, i) => (
            <li key={i}>{item}</li>
          ))}
        </ul>
      ) : (
        <p className={styles.empty}>{empty}</p>
      )}
    </div>
  );
}

export function ComparisonModal({
  comparison,
  onClose,
}: {
  comparison: DocumentComparison;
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
        aria-labelledby="comparison-title"
        onClick={(e) => e.stopPropagation()}
      >
        <div className={styles.docRow}>
          <svg
            className={styles.docIcon}
            width="22"
            height="22"
            viewBox="0 0 22 22"
            fill="none"
            role="img"
            aria-label={t('documents.userDocumentsIconLabel')}
          >
            <path
              d="M4 4h6l3 3v10a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1Z"
              stroke="currentColor"
              strokeWidth="1.2"
              strokeLinejoin="round"
            />
            <path
              d="M12 8h6l3 3v9a1 1 0 0 1-1 1h-8a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1Z"
              stroke="currentColor"
              strokeWidth="1.2"
              strokeLinejoin="round"
            />
          </svg>
          <div>
            <h2 className={styles.heading} id="comparison-title">
              {t('documents.comparingTitle', {
                filenameA: comparison.document_a_filename,
                filenameB: comparison.document_b_filename,
              })}
            </h2>
            <p className={styles.tag}>{t('documents.userDocumentsTag')}</p>
          </div>
        </div>

        <p className={styles.disclaimer} role="note">
          {comparison.disclaimer}
        </p>

        <p className={styles.summaryText}>{comparison.comparison_summary}</p>

        <DeltaSection
          label={t('documents.onlyIn', { filename: comparison.document_a_filename })}
          items={comparison.only_in_a}
          empty={t('documents.nothingOnlyInThis')}
        />
        <DeltaSection
          label={t('documents.onlyIn', { filename: comparison.document_b_filename })}
          items={comparison.only_in_b}
          empty={t('documents.nothingOnlyInThis')}
        />
        <DeltaSection
          label={t('documents.presentInBothButDifferent')}
          items={comparison.changed}
          empty={t('documents.noDifferingTerms')}
        />
        <DeltaSection
          label={t('documents.riskShifts')}
          items={comparison.risk_shifts}
          empty={t('documents.noRiskShifts')}
          risk
        />

        <div className={styles.actions}>
          <button className={styles.secondary} type="button" onClick={onClose}>
            {t('documents.close')}
          </button>
        </div>
      </div>
    </div>
  );
}
