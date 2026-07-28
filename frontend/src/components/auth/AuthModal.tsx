import { useEffect, useRef, useState, type FormEvent } from 'react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../contexts/useAuth';
import styles from './AuthModal.module.css';

interface AuthModalProps {
  onClose: () => void;
  /** False when used as the mandatory login gate (AppLayout) — there's
   * nothing to cancel back to, so the Cancel button and Escape/
   * click-outside dismissal are all pointless rather than just unused.
   * Defaults true so every other existing caller (AuthStatus's "Sign in"
   * trigger) is unaffected. */
  showCancel?: boolean;
}

/**
 * Sign in / create account — same overlay+dialog pattern as
 * DraftLetterModal/ConsentNotice (Escape closes, click-outside closes,
 * focus moves in on open) rather than a new visual language.
 */
export function AuthModal({ onClose, showCancel = true }: AuthModalProps) {
  const { t } = useTranslation();
  const { login, register } = useAuth();
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const closeRef = useRef<HTMLButtonElement>(null);
  const emailRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (showCancel) {
      closeRef.current?.focus();
    } else {
      emailRef.current?.focus();
    }
    if (!showCancel) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [onClose, showCancel]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      if (mode === 'login') {
        await login(email, password);
      } else {
        await register(email, password);
      }
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : t('auth.genericError'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      className={showCancel ? styles.overlay : `${styles.overlay} ${styles.overlayGate}`}
      onClick={showCancel ? onClose : undefined}
    >
      {!showCancel && (
        <div className={styles.gateBrand} aria-hidden="true">
          <svg width="30" height="30" viewBox="0 0 30 30" fill="none">
            <circle cx="15" cy="15" r="13" stroke="var(--ink)" strokeWidth="1.6" />
            <circle
              cx="15"
              cy="15"
              r="8.5"
              stroke="var(--ink)"
              strokeWidth="1"
              strokeDasharray="1.6 2.6"
            />
            <path
              d="M11 15.2L13.6 17.8L19 12"
              stroke="var(--seal)"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
          <span className={styles.gateBrandText}>Lexora</span>
        </div>
      )}
      <div
        className={styles.dialog}
        role="dialog"
        aria-modal="true"
        aria-labelledby="auth-title"
        onClick={(e) => e.stopPropagation()}
      >
        <h2 className={styles.heading} id="auth-title">
          {mode === 'login' ? t('auth.signInTitle') : t('auth.createAccountTitle')}
        </h2>
        <p className={styles.subheading}>
          {mode === 'login' ? t('auth.signInSubtitle') : t('auth.createAccountSubtitle')}
        </p>

        <form className={styles.form} onSubmit={(e) => void handleSubmit(e)}>
          <label className={styles.label} htmlFor="auth-email">
            {t('auth.email')}
          </label>
          <input
            id="auth-email"
            ref={emailRef}
            className={styles.input}
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="email"
          />

          <label className={styles.label} htmlFor="auth-password">
            {t('auth.password')}
          </label>
          <input
            id="auth-password"
            className={styles.input}
            type="password"
            required
            minLength={mode === 'register' ? 8 : undefined}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
          />
          {mode === 'register' && <p className={styles.hint}>{t('auth.passwordHint')}</p>}

          {error && (
            <p className={styles.error} role="alert">
              {error}
            </p>
          )}

          <div className={styles.actions}>
            {showCancel && (
              <button className={styles.secondary} type="button" onClick={onClose} ref={closeRef}>
                {t('auth.cancel')}
              </button>
            )}
            <button className={styles.primary} type="submit" disabled={submitting}>
              {submitting
                ? t('auth.working')
                : mode === 'login'
                  ? t('auth.signInAction')
                  : t('auth.createAccountAction')}
            </button>
          </div>
        </form>

        <button
          className={styles.switchMode}
          type="button"
          onClick={() => {
            setMode(mode === 'login' ? 'register' : 'login');
            setError(null);
          }}
        >
          {mode === 'login' ? t('auth.switchToRegister') : t('auth.switchToLogin')}
        </button>
      </div>
    </div>
  );
}
