import type { Jurisdiction } from '../../types/answer';
import styles from './JurisdictionBadge.module.css';

/**
 * Mockup badge: 🇮🇳 India · State on a white pill. `state` is null until
 * confirmed — the badge degrades to "India" alone. The schema's `forum`
 * field is not displayed in the mockup; it's exposed via title/aria for
 * now (flagged in the Phase 3 fidelity notes).
 */
export function JurisdictionBadge({ jurisdiction }: { jurisdiction: Jurisdiction }) {
  return (
    <span className={styles.badge} title={jurisdiction.forum ?? undefined}>
      <span aria-hidden="true">🇮🇳</span> India
      {jurisdiction.state ? ` · ${jurisdiction.state}` : ''}
    </span>
  );
}
