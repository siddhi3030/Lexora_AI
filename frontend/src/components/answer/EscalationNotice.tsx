import styles from './EscalationNotice.module.css';

/**
 * Minimal Phase 2 escalation rendering: heading + the answer's escalation
 * guidance. The polished dedicated escalation screen (DLSA referral flow)
 * is Phase 3.
 */
export function EscalationNotice({ summary }: { summary: string }) {
  return (
    <div className={styles.notice} role="alert">
      <h3 className={styles.heading}>This needs a licensed professional</h3>
      <p className={styles.text}>{summary}</p>
    </div>
  );
}
