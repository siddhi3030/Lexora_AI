import styles from './LoadingState.module.css';

export function LoadingState() {
  return (
    <div className={styles.wrap} role="status">
      <span className={styles.spinner} aria-hidden="true" />
      <span className={styles.text}>Retrieving sources · verifying citations…</span>
    </div>
  );
}
