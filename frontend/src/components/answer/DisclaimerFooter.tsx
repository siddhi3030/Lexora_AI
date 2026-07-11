import type { RiskLevel } from '../../types/answer';
import styles from './DisclaimerFooter.module.css';

/**
 * Disclaimer tiering per the schema doc: the base line always shows;
 * medium risk adds the procedure/deadline caution; high risk is handled by
 * the escalation path (no substantive content), so the base line suffices.
 */
const BASE = 'This is general legal information, not legal advice.';
const MEDIUM_ADDON =
  ' Procedures and deadlines vary by state and forum; verify with the cited state/court materials before acting.';

interface DisclaimerFooterProps {
  riskLevel: RiskLevel;
  answerId: string;
}

export function DisclaimerFooter({ riskLevel, answerId }: DisclaimerFooterProps) {
  return (
    <footer className={styles.footer}>
      <p>{riskLevel === 'medium' ? BASE + MEDIUM_ADDON : BASE}</p>
      <span className={styles.answerId}>{answerId}</span>
    </footer>
  );
}
