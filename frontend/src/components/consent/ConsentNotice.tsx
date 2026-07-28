import { useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import styles from './ConsentNotice.module.css';

/**
 * DPDP Act 2023 consent capture (06_COMPLIANCE_SAFETY_CHECKLIST.md §3:
 * "Consent capture is explicit, itemized, and separate from general terms
 * of service"). The backend hard-requires `consent_confirmed: true` before
 * any query reaches Gemini/Groq (generation/consent.py) — this is the
 * one-time notice that earns that flag. Shown the moment a user tries to
 * submit their first query in a session (routes/HomePage.tsx holds the
 * query and shows this instead of calling the API); acknowledging it sets
 * a session flag so it isn't shown again this tab session, and every
 * request after that sends `consent_confirmed: true`.
 *
 * Deliberately no Escape-to-dismiss or overlay-click-to-close, unlike
 * DraftLetterModal — a consent notice that can be bypassed without
 * reading it isn't consent.
 *
 * Hindi copy (locales/hi.json's `consent` namespace) is machine-drafted
 * and flagged for native-speaker/legal review — see
 * locales/TRANSLATION_REVIEW.md. Not blocking for this phase (the
 * kickoff's own instruction is to flag, not to block shipping), but do
 * not treat the Hindi wording here as production-final.
 */
export function ConsentNotice({ onAcknowledge }: { onAcknowledge: () => void }) {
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
        aria-labelledby="consent-title"
      >
        <h2 className={styles.heading} id="consent-title">
          {t('consent.title')}
        </h2>
        <p className={styles.text}>{t('consent.body1')}</p>
        <p className={styles.text}>{t('consent.body2')}</p>
        <p className={styles.text}>{t('consent.body3')}</p>
        <div className={styles.actions}>
          <button
            className={styles.primary}
            type="button"
            onClick={onAcknowledge}
            ref={acknowledgeRef}
          >
            {t('consent.acknowledge')}
          </button>
        </div>
      </div>
    </div>
  );
}
