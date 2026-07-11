import type { JurisdictionConfidence } from '../../types/answer';
import styles from './ConfidenceMeter.module.css';

const LEVEL_TEXT: Record<JurisdictionConfidence, string> = {
  high: 'High',
  medium: 'Medium',
  low: 'Low',
};

/**
 * Fill widths: 84% for high comes from the mockup; medium/low are derived
 * stops. The mockup also shows a numeric "84%" text label, but the schema
 * has no numeric confidence — rendering one would be invented precision,
 * so the number is omitted (flagged in the Phase 3 fidelity notes).
 */
const LEVEL_FILL: Record<JurisdictionConfidence, string> = {
  high: '84%',
  medium: '56%',
  low: '28%',
};

export function ConfidencePill({ confidence }: { confidence: JurisdictionConfidence }) {
  return (
    <span className={styles.pill}>
      <span className={styles.dot} aria-hidden="true" />
      {LEVEL_TEXT[confidence]} confidence
    </span>
  );
}

export function ConfidenceMeter({
  confidence,
  sourceCount,
}: {
  confidence: JurisdictionConfidence;
  sourceCount: number;
}) {
  const label = `Confidence: ${LEVEL_TEXT[confidence]} — grounded in ${sourceCount} official ${
    sourceCount === 1 ? 'source' : 'sources'
  }`;
  return (
    <div className={styles.meter} role="img" aria-label={label}>
      <div className={styles.track}>
        <div className={styles.fill} style={{ width: LEVEL_FILL[confidence] }} />
      </div>
      <div className={styles.label} aria-hidden="true">
        <span>{label}</span>
      </div>
    </div>
  );
}
