import { useTranslation } from 'react-i18next';
import { setStoredLanguage, type LanguageCode } from '../../i18n/languagePreference';
import styles from './LanguageSwitcher.module.css';

/**
 * Header language toggle — no login required (Feature #5/accounts isn't
 * built yet), so this is purely a localStorage preference for now. See
 * i18n/languagePreference.ts: the storage key and value shape already
 * match what a future `users.preferred_language` column would hold, so
 * wiring account-level sync in later is a read/write swap, not a rewrite.
 */
export function LanguageSwitcher() {
  const { i18n } = useTranslation();
  const current = (i18n.resolvedLanguage ?? 'en') as LanguageCode;

  const setLanguage = (language: LanguageCode) => {
    if (language === current) return;
    setStoredLanguage(language);
    void i18n.changeLanguage(language);
  };

  return (
    <div className={styles.switcher} role="group" aria-label={i18n.t('language.label')}>
      <button
        type="button"
        className={styles.option}
        aria-pressed={current === 'en'}
        onClick={() => setLanguage('en')}
      >
        {i18n.t('language.english')}
      </button>
      <button
        type="button"
        className={styles.option}
        aria-pressed={current === 'hi'}
        onClick={() => setLanguage('hi')}
      >
        {i18n.t('language.hindi')}
      </button>
    </div>
  );
}
