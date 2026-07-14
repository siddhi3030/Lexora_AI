import { useEffect, useState } from 'react';
import { fetchCoverage } from '../../api/coverageService';
import type { CoverageResponse } from '../../types/coverage';
import styles from './CoverageSidebar.module.css';

/**
 * Collapsible "what Lexora covers" panel — names only, no descriptions,
 * no seal icon (this isn't citing a specific source, it's describing
 * corpus coverage). Both lists come from GET /api/coverage; `current` is
 * queried live from the real documents table on every request, so this
 * component never hardcodes an Act list of its own — see
 * backend/app/routers/coverage.py and coverageService.ts for why that
 * matters here specifically.
 */
export function CoverageSidebar() {
  const [open, setOpen] = useState(false);
  const [coverage, setCoverage] = useState<CoverageResponse | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    if (!open || coverage || error) return;
    let ignore = false;
    fetchCoverage()
      .then((data) => {
        if (!ignore) setCoverage(data);
      })
      .catch(() => {
        if (!ignore) setError(true);
      });
    return () => {
      ignore = true;
    };
  }, [open, coverage, error]);

  return (
    <div className={styles.wrap}>
      <button
        type="button"
        className={styles.toggle}
        aria-expanded={open}
        aria-controls="coverage-panel"
        onClick={() => setOpen((v) => !v)}
      >
        What Lexora covers
        <svg
          className={styles.chevron}
          width="12"
          height="12"
          viewBox="0 0 14 14"
          fill="none"
          aria-hidden="true"
        >
          <path
            d="M3 5.5L7 9.5L11 5.5"
            stroke="currentColor"
            strokeWidth="1.6"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </button>

      {open && (
        <div className={styles.panel} id="coverage-panel">
          {error && <p className={styles.text}>Coverage information isn’t available right now.</p>}
          {!error && !coverage && <p className={styles.text}>Loading…</p>}
          {coverage && (
            <>
              <p className={styles.label}>Currently covers</p>
              <ul className={styles.list}>
                {coverage.current.map((title) => (
                  <li key={title}>{title}</li>
                ))}
              </ul>

              <p className={styles.label}>Coming soon</p>
              {coverage.coming_soon.length > 0 ? (
                <ul className={styles.list}>
                  {coverage.coming_soon.map((title) => (
                    <li key={title}>{title}</li>
                  ))}
                </ul>
              ) : (
                <p className={styles.text}>More coverage is being added.</p>
              )}
            </>
          )}
        </div>
      )}
    </div>
  );
}
