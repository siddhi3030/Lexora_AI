export type LanguageCode = 'en' | 'hi';

export const SUPPORTED_LANGUAGES: readonly LanguageCode[] = ['en', 'hi'];

/**
 * localStorage key deliberately matches the name of the future `users.preferred_language`
 * column, not a generic "lexora_lang" — Feature #5 (accounts) isn't built yet, so this is a
 * pure client-side preference for now, but the value/shape is exactly what a future
 * account-sync layer would read and write, not a throwaway key that needs migrating later.
 */
const STORAGE_KEY = 'preferred_language';

export const DEFAULT_LANGUAGE: LanguageCode = 'en';

function isSupportedLanguage(value: string | null): value is LanguageCode {
  return value !== null && (SUPPORTED_LANGUAGES as readonly string[]).includes(value);
}

export function getStoredLanguage(): LanguageCode {
  const stored = localStorage.getItem(STORAGE_KEY);
  return isSupportedLanguage(stored) ? stored : DEFAULT_LANGUAGE;
}

export function setStoredLanguage(language: LanguageCode): void {
  localStorage.setItem(STORAGE_KEY, language);
}
