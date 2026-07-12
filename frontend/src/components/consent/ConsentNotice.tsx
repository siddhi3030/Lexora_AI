import { useEffect, useRef } from 'react';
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
 */
export function ConsentNotice({ onAcknowledge }: { onAcknowledge: () => void }) {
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
          Before your first question
        </h2>
        <p className={styles.text}>
          Lexora sends your question text to a third-party AI provider (Google Gemini, or Groq if
          Gemini is unavailable) to generate an answer. Only your question and the official legal
          sources Lexora retrieves are sent — no account or identifying information.
        </p>
        <p className={styles.text}>
          Avoid including personal details you don’t need to (names, phone numbers, exact addresses)
          — Lexora doesn’t need them to answer a general legal question.
        </p>
        <p className={styles.text}>
          This is general legal information, not legal advice, and Lexora will say so on every
          answer.
        </p>
        <div className={styles.actions}>
          <button
            className={styles.primary}
            type="button"
            onClick={onAcknowledge}
            ref={acknowledgeRef}
          >
            I understand — send my question
          </button>
        </div>
      </div>
    </div>
  );
}
