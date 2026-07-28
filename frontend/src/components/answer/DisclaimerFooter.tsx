import { useTranslation } from 'react-i18next';
import type { StandardAnswer } from '../../types/answer';
import styles from './DisclaimerFooter.module.css';

/**
 * Risk-tiered disclaimer (schema doc) in the mockup's phrasing. Standard
 * answers only carry low/medium risk — high risk is the escalation variant,
 * which renders no substantive answer at all.
 *
 * Phase A (Hindi support) deliberately does NOT run this text through the
 * backend's per-request translation service (services/translation.py):
 * this is static, compliance-load-bearing copy (the line the whole
 * product's unauthorized-practice-of-law posture rests on,
 * 06_COMPLIANCE_SAFETY_CHECKLIST.md §2), not per-query LLM output — a
 * human-reviewable, versioned locale string is a better fit than a
 * non-deterministic LLM call on every answer, and it's exactly what
 * `locales/hi.json`'s `disclaimer` namespace is for (flagged in
 * locales/TRANSLATION_REVIEW.md pending native-speaker/legal review).
 */
export function DisclaimerFooter({ riskLevel }: { riskLevel: StandardAnswer['risk_level'] }) {
  const { t } = useTranslation();
  const tiered =
    riskLevel === 'medium'
      ? t('disclaimer.base') + t('disclaimer.mediumAddon')
      : t('disclaimer.base');
  return <p className={styles.footer}>{tiered + t('disclaimer.provenance')}</p>;
}
