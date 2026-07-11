import styles from './NextSteps.module.css';

/**
 * Renders next_steps as buttons per the mockup. Actions are intentionally
 * inert in Phase 2 (mock data); Phase 3 wires the draft-letter flow and
 * Phase 9 the rest.
 */
export function NextSteps({ steps }: { steps: string[] }) {
  if (steps.length === 0) return null;
  return (
    <div className={styles.row}>
      {steps.map((step, i) => (
        <button
          key={step}
          type="button"
          className={i === 0 ? `${styles.button} ${styles.primary}` : styles.button}
        >
          {step}
        </button>
      ))}
    </div>
  );
}
