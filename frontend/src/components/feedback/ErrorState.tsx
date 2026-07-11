import styles from './ErrorState.module.css';

/**
 * Request failure — deliberately distinct from escalation: a failure means
 * "nothing was retrieved", not "this needs a professional". Uses the
 * mockup's risk tokens; escalation stays calm (no red).
 */
export function ErrorState({ onRetry }: { onRetry: () => void }) {
  return (
    <div className={styles.card} role="alert">
      <h2 className={styles.heading}>Couldn’t reach Lexora’s sources</h2>
      <p className={styles.text}>
        The request failed before anything was retrieved, so there’s no answer to show — and no
        partial one to double-check. Your question is fine; the connection wasn’t. Try again in a
        moment.
      </p>
      <button className={styles.retry} type="button" onClick={onRetry}>
        Try again
      </button>
    </div>
  );
}
