import { useTranslation } from 'react-i18next';
import type { RiskFlag } from '../../types/answer';
import { SourceCard } from '../answer/SourceCard';
import styles from './RiskFlagCard.module.css';

const SEVERITY_LABEL_KEY: Record<RiskFlag['severity'], string> = {
  low: 'scan.severityLow',
  medium: 'scan.severityMedium',
  high: 'scan.severityHigh',
};

/**
 * One risk flag: severity badge, plain-language "why this matters," then
 * the citation grounding it — rendered with the existing SourceCard
 * component (components/answer/SourceCard.tsx), not a new citation
 * component. A flag only ever reaches this component already grounded in
 * a real, citation-gate-verified source (scan/risk_flagging.py never
 * lets an unverified one through), so SourceCard's verified-seal
 * treatment is always correct here.
 *
 * `flag.clause_text`/`flag.concern` are backend-generated content
 * (translated for display server-side in Phase B); `flag.citation` goes
 * through SourceCard, which never translates `title`/`quoted_passage` —
 * see SourceCard.tsx's docstring for why.
 */
export function RiskFlagCard({ flag }: { flag: RiskFlag }) {
  const { t } = useTranslation();
  return (
    <article className={styles.card}>
      <div className={styles.header}>
        <span className={styles.severityBadge} data-severity={flag.severity}>
          {t(SEVERITY_LABEL_KEY[flag.severity])}
        </span>
      </div>
      <p className={styles.clause}>&ldquo;{flag.clause_text}&rdquo;</p>
      <p className={styles.concern}>{flag.concern}</p>
      <SourceCard source={flag.citation} />
    </article>
  );
}
