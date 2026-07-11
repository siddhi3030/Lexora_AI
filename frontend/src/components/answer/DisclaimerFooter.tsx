import type { StandardAnswer } from '../../types/answer';
import styles from './DisclaimerFooter.module.css';

/**
 * Risk-tiered disclaimer (schema doc) in the mockup's phrasing. Standard
 * answers only carry low/medium risk — high risk is the escalation variant,
 * which renders no substantive answer at all. The citation-provenance
 * sentence is the mockup's own copy and describes the product contract;
 * the mock-data notice above the answer covers the fact that Phase 2/3
 * content is fabricated.
 */
const BASE = 'General legal information, not legal advice.';
const MEDIUM_ADDON =
  ' Procedures and deadlines vary by state and forum — verify with the cited state materials before acting.';
const PROVENANCE =
  ' Every citation above traces to a retrieved official source; Lexora never generates a citation from memory.';

export function DisclaimerFooter({ riskLevel }: { riskLevel: StandardAnswer['risk_level'] }) {
  const tiered = riskLevel === 'medium' ? BASE + MEDIUM_ADDON : BASE;
  return <p className={styles.footer}>{tiered + PROVENANCE}</p>;
}
