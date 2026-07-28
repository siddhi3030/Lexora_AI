import { useTranslation } from 'react-i18next';
import type { DocumentSummary } from '../../types/summary';
import styles from './DocumentSummaryModal.module.css';

/**
 * Feature #3 result view. Same overlay+dialog pattern as DocumentsModal/
 * AuthModal — no new visual language. Deliberately no verified-seal icon
 * anywhere here (same principle as SourceCard's `user_document` treatment,
 * Feature #5): this is the user's own document, not verified law, and
 * that must stay visually unambiguous. The disclaimer is a bordered
 * notice near the top of the view, not a small footer line — the kickoff
 * asked for it to be genuinely visible, not buried.
 *
 * `summary.summary`/`obligations`/`deadlines`/`risk_flags`/`disclaimer`
 * are backend-generated content — out of Phase A's translation scope
 * (that phase only covers /api/query's StandardAnswer fields), so these
 * render in whatever language the backend produced them in (English).
 * Only this modal's static UI chrome (section labels, close button) is
 * localized.
 */
function SummarySection({
  label,
  items,
  empty,
}: {
  label: string;
  items: string[];
  empty: string;
}) {
  return (
    <div className={styles.section}>
      <p className={styles.sectionLabel}>{label}</p>
      {items.length > 0 ? (
        <ul className={styles.list}>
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

export function DocumentSummaryModal({
  summary,
  onClose,
}: {
  summary: DocumentSummary;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  return (
    <div
      className={styles.overlay}
      onClick={(e) => {
        // Stops here deliberately: this overlay is nested inside
        // DocumentsModal's own overlay in the DOM (rendered from within
        // it, not via a portal), so an unstopped click would bubble up
        // and close DocumentsModal too, not just this dialog.
        e.stopPropagation();
        onClose();
      }}
    >
      <div
        className={styles.dialog}
        role="dialog"
        aria-modal="true"
        aria-labelledby="summary-title"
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
          <div>
            <h2 className={styles.heading} id="summary-title">
              {t('documents.summaryTitle', { filename: summary.filename })}
            </h2>
            <p className={styles.tag}>{t('documents.userDocumentTag')}</p>
          </div>
        </div>

        <p className={styles.disclaimer} role="note">
          {summary.disclaimer}
        </p>

        <p className={styles.summaryText}>{summary.summary}</p>

        <SummarySection
          label={t('documents.obligations')}
          items={summary.obligations}
          empty={t('documents.noObligations')}
        />
        <SummarySection
          label={t('documents.deadlines')}
          items={summary.deadlines}
          empty={t('documents.noDeadlines')}
        />
        <SummarySection
          label={t('documents.riskFlags')}
          items={summary.risk_flags}
          empty={t('documents.noRiskFlags')}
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
