import { useTranslation } from 'react-i18next';
import type { JurisdictionConfidence } from '../../types/answer';
import styles from './ConfidenceMeter.module.css';

const LEVEL_TEXT_KEY: Record<JurisdictionConfidence, string> = {
  high: 'answer.confidenceHigh',
  medium: 'answer.confidenceMedium',
  low: 'answer.confidenceLow',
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
  const { t } = useTranslation();
  return (
    <span className={styles.pill}>
      <span className={styles.dot} aria-hidden="true" />
      {t('answer.confidence', { level: t(LEVEL_TEXT_KEY[confidence]) })}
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
  const { t } = useTranslation();
  const label = t('answer.confidenceAria', {
    level: t(LEVEL_TEXT_KEY[confidence]),
    count: sourceCount,
  });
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
