import type { JurisdictionConfidence } from '../../types/answer';
import styles from './ConfidenceMeter.module.css';

const FILL_COUNT: Record<JurisdictionConfidence, number> = { low: 1, medium: 2, high: 3 };

export function ConfidenceMeter({ confidence }: { confidence: JurisdictionConfidence }) {
  const filled = FILL_COUNT[confidence];
  return (
    <div className={styles.wrap} role="img" aria-label={`Jurisdiction confidence: ${confidence}`}>
      <span className={styles.label}>Confidence</span>
      <span className={styles.segments}>
        {[1, 2, 3].map((i) => (
          <span
            key={i}
            className={i <= filled ? `${styles.segment} ${styles.filled}` : styles.segment}
          />
        ))}
      </span>
      <span className={styles.value}>{confidence}</span>
    </div>
  );
}
