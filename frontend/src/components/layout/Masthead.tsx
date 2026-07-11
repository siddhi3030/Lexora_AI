import { SealIcon } from '../SealIcon';
import styles from './Masthead.module.css';

export function Masthead() {
  return (
    <header className={styles.masthead}>
      <div className={styles.inner}>
        <div className={styles.brand}>
          <SealIcon size={36} className={styles.seal} />
          <div>
            <h1 className={styles.wordmark}>Lexora</h1>
            <p className={styles.tagline}>Jurisdiction-aware legal information · India</p>
          </div>
        </div>
        <p className={styles.buildNote}>
          Phase 1 · Foundation
          <br />
          Build v0.1
        </p>
      </div>
    </header>
  );
}
