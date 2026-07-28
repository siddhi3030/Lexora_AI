import { useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import styles from './DraftLetterModal.module.css';

/**
 * Phase 3 preview of the draft-letter feature. Deliberately non-functional:
 * generation arrives with the live backend (Phase 9). The letter is
 * template/variable-driven per the compliance checklist — placeholders are
 * shown as chips, never free-written legal claims.
 */

function Var({ children }: { children: string }) {
  return <span className={styles.var}>[{children}]</span>;
}

export function DraftLetterModal({ onClose }: { onClose: () => void }) {
  const { t } = useTranslation();
  const closeRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    closeRef.current?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [onClose]);

  return (
    <div className={styles.overlay} onClick={onClose}>
      <div
        className={styles.dialog}
        role="dialog"
        aria-modal="true"
        aria-labelledby="letter-title"
        aria-describedby="letter-note"
        onClick={(e) => e.stopPropagation()}
      >
        <h2 className={styles.heading} id="letter-title">
          {t('draftLetter.heading')}
        </h2>
        <p className={styles.subheading}>{t('draftLetter.subheading')}</p>

        <div className={styles.sheet}>
          <p>
            {t('draftLetter.toLine')} <Var>landlord’s full name</Var>, <Var>landlord’s address</Var>
          </p>
          <p>
            {t('draftLetter.fromLine')} <Var>your full name</Var>, <Var>your address</Var> ·{' '}
            {t('draftLetter.dateLine')} <Var>date</Var>
          </p>
          <p>
            {t('draftLetter.subjectLine')}
            <Var>amount</Var>
          </p>
          <p>
            I was a tenant at <Var>rental property address</Var> under the lease dated{' '}
            <Var>lease date</Var>. I vacated and returned possession on <Var>vacating date</Var>.
          </p>
          <p>
            Under the applicable rent framework, the security deposit of ₹<Var>amount</Var> is due
            to be refunded, less lawful itemized deductions. <Var>days since vacating</Var> days
            have passed without a refund or an itemized statement.
          </p>
          <p>
            I request the refund of ₹<Var>amount</Var> within <Var>response window</Var> of
            receiving this letter, failing which I may approach the appropriate forum, including the
            Rent Court.
          </p>
          <p>
            Sincerely, <Var>your full name</Var> · <Var>phone / email</Var>
          </p>
        </div>

        <p className={styles.note} id="letter-note">
          {t('draftLetter.note')}
        </p>

        <div className={styles.actions}>
          <button className={styles.secondary} type="button" onClick={onClose} ref={closeRef}>
            {t('draftLetter.close')}
          </button>
          <button className={styles.primary} type="button" disabled aria-describedby="letter-note">
            {t('draftLetter.downloadPdf')}
          </button>
        </div>
      </div>
    </div>
  );
}
