import type { Jurisdiction } from '../../types/answer';
import styles from './JurisdictionBadge.module.css';

export function JurisdictionBadge({ jurisdiction }: { jurisdiction: Jurisdiction }) {
  return (
    <div className={styles.wrap}>
      <span className={styles.badge}>
        {jurisdiction.country} · {jurisdiction.state}
      </span>
      <span className={styles.forum}>{jurisdiction.forum}</span>
    </div>
  );
}
