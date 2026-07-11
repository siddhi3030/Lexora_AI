import { useState } from 'react';
import { DraftLetterModal } from './DraftLetterModal';
import styles from './NextSteps.module.css';

const LETTER_PATTERN = /\b(letter|draft)\b/i;

/**
 * next_steps as secondary pill buttons per the mockup. The draft-letter
 * step opens the template preview modal (Phase 3); remaining steps go live
 * with the backend (Phase 9) and are inert until then.
 */
export function NextSteps({ steps }: { steps: string[] }) {
  const [letterOpen, setLetterOpen] = useState(false);

  if (steps.length === 0) return null;
  return (
    <div className={styles.row}>
      {steps.map((step) =>
        LETTER_PATTERN.test(step) ? (
          <button
            key={step}
            type="button"
            className={styles.secondary}
            aria-haspopup="dialog"
            onClick={() => setLetterOpen(true)}
          >
            {step}
          </button>
        ) : (
          <button key={step} type="button" className={styles.secondary}>
            {step}
          </button>
        ),
      )}
      {letterOpen && <DraftLetterModal onClose={() => setLetterOpen(false)} />}
    </div>
  );
}
