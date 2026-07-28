import { useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import styles from './DocumentScanConsentNotice.module.css';

/**
 * Document Scan & Risk Flagging's own itemized DPDP consent — separate
 * from the general query-time consent (components/consent/ConsentNotice.tsx)
 * and from Feature #5's logged-in, permanently-stored document consent
 * (accounts/consent.py). This feature is anonymous and ephemeral: nothing
 * here gets stored, so there is no account row to remember a past
 * confirmation against — shown fresh each session, same "shown the moment
 * a user tries to submit, sets a session flag" pattern as the general
 * ConsentNotice, mirrored deliberately rather than invented fresh.
 *
 * Hindi copy (locales/hi.json's `scan.consent*` keys) is machine-drafted
 * and flagged for native-speaker/legal review — see
 * locales/TRANSLATION_REVIEW.md.
 */
export function DocumentScanConsentNotice({ onAcknowledge }: { onAcknowledge: () => void }) {
  const { t } = useTranslation();
  const acknowledgeRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    acknowledgeRef.current?.focus();
  }, []);

  return (
    <div className={styles.overlay}>
      <div
        className={styles.dialog}
        role="dialog"
        aria-modal="true"
        aria-labelledby="scan-consent-title"
      >
        <h2 className={styles.heading} id="scan-consent-title">
          {t('scan.consentTitle')}
        </h2>
        <p className={styles.text}>{t('scan.consentBody1')}</p>
        <p className={styles.text}>{t('scan.consentBody2')}</p>
        <p className={styles.text}>{t('scan.consentBody3')}</p>
        <p className={styles.text}>{t('scan.consentBody4')}</p>
        <div className={styles.actions}>
          <button
            className={styles.primary}
            type="button"
            onClick={onAcknowledge}
            ref={acknowledgeRef}
          >
            {t('scan.consentAcknowledge')}
          </button>
        </div>
      </div>
    </div>
  );
}
