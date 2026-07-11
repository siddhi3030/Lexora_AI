import styles from './LoadingState.module.css';

export function LoadingState({ state }: { state?: string | null }) {
  return (
    <div className={styles.wrap} role="status">
      <span className={styles.spinner} aria-hidden="true" />
      {state ? `Checking official ${state} sources…` : 'Checking official sources…'}
    </div>
  );
}
