import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { fetchCoverage } from '../../api/coverageService';
import type { CoverageResponse } from '../../types/coverage';
import styles from './CoverageSidebar.module.css';

/**
 * Desktop coverage navigation with a mobile drawer. Both lists still come
 * from GET /api/coverage, so the visual redesign cannot drift from the
 * backend's actual ingested corpus. Act titles themselves are official
 * legal document names and are left untranslated, same reasoning as
 * source titles in SourceCard.tsx.
 */
export function CoverageSidebar() {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const [coverage, setCoverage] = useState<CoverageResponse | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    if (coverage || error) return;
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
        className={styles.mobileToggle}
        aria-expanded={open}
        aria-controls="coverage-sidebar"
        onClick={() => setOpen((v) => !v)}
      >
        <span aria-hidden="true">☰</span>
        {t('coverage.toggleLabel')}
      </button>
      {open && (
        <button
          className={styles.backdrop}
          type="button"
          aria-label={t('coverage.closeMenu')}
          onClick={() => setOpen(false)}
        />
      )}
      <aside
        className={`${styles.sidebar} ${open ? styles.sidebarOpen : ''}`}
        id="coverage-sidebar"
      >
        <div className={styles.sidebarHeader}>
          <h2>{t('coverage.toggleLabel')}</h2>
          <button
            className={styles.close}
            type="button"
            aria-label={t('coverage.closeMenu')}
            onClick={() => setOpen(false)}
          >
            ×
          </button>
        </div>
        {error && <p className={styles.text}>{t('coverage.unavailable')}</p>}
        {!error && !coverage && <p className={styles.text}>{t('coverage.loading')}</p>}
        {coverage && (
          <>
            <section className={styles.section} aria-labelledby="current-coverage">
              <p className={styles.label} id="current-coverage">
                {t('coverage.currentlyCovers')}
              </p>
              <ul className={styles.list}>
                {coverage.current.map((title) => (
                  <li className={styles.currentItem} key={title}>
                    <span className={styles.available} aria-hidden="true" />
                    <span>{title}</span>
                  </li>
                ))}
              </ul>
            </section>
            <section className={styles.section} aria-labelledby="coming-soon-coverage">
              <p className={styles.label} id="coming-soon-coverage">
                {t('coverage.comingSoon')}
              </p>
              {coverage.coming_soon.length > 0 ? (
                <ul className={styles.list}>
                  {coverage.coming_soon.map((title) => (
                    <li className={styles.comingSoonItem} key={title}>
                      <span className={styles.comingSoon} aria-hidden="true" />
                      <span>
                        {title.includes('Landlord') ? t('coverage.landlordTenantLabel') : title}
                      </span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className={styles.text}>{t('coverage.moreComingSoon')}</p>
              )}
            </section>
          </>
        )}
      </aside>
    </div>
  );
}
