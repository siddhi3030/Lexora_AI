import { AuthStatus } from './AuthStatus';
import styles from './Masthead.module.css';

/**
 * Masthead per lexora_ui_concept_v1.html: two-tone 30px seal (ink rings,
 * seal-green check), Zilla Slab wordmark, mono tagline, right-aligned
 * build note. The mockup masthead has no bottom rule and no surface band.
 * `AuthStatus` (Feature #5) sits above the build note in that same
 * right-aligned slot — the one place in the layout a persistent,
 * always-visible account control belongs.
 */
export function Masthead() {
  return (
    <header className={styles.masthead}>
      <div className={styles.wordmark}>
        {/* two-tone per mockup: ink rings, seal-green check. Inline style for
            the strokes — var() is unreliable in SVG presentation attributes. */}
        <svg width="30" height="30" viewBox="0 0 30 30" fill="none" aria-hidden="true">
          <circle cx="15" cy="15" r="13" style={{ stroke: 'var(--ink)' }} strokeWidth="1.6" />
          <circle
            cx="15"
            cy="15"
            r="8.5"
            style={{ stroke: 'var(--ink)' }}
            strokeWidth="1"
            strokeDasharray="1.6 2.6"
          />
          <path
            d="M11 15.2L13.6 17.8L19 12"
            style={{ stroke: 'var(--seal)' }}
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
        <div>
          <h1 className={styles.wordmarkText}>Lexora</h1>
          <p className={styles.tagline}>Grounded in Indian law — not guesses</p>
        </div>
      </div>
      <div className={styles.right}>
        <AuthStatus />
        <p className={styles.buildNote}>
          Local prototype
          <br />
          Real backend, real sources
        </p>
      </div>
    </header>
  );
}
