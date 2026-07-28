import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { AuthModal } from '../auth/AuthModal';
import { useAuth } from '../../contexts/useAuth';
import styles from './AuthStatus.module.css';

/** Sign-in control in the masthead (Feature #5) — logged out shows "Sign
 * in"; logged in shows the account email plus "My documents" and "Sign
 * out". Deliberately not a route: this app has one page, and every other
 * secondary flow (consent, draft letter) is already a modal here. */
type AuthStatusProps = {
  onOpenDocuments: () => void;
};

export function AuthStatus({ onOpenDocuments }: AuthStatusProps) {
  const { t } = useTranslation();
  const { user, loading, logout } = useAuth();
  const [showAuth, setShowAuth] = useState(false);

  if (loading) return null;

  if (!user) {
    return (
      <>
        <button className={styles.signIn} type="button" onClick={() => setShowAuth(true)}>
          {t('masthead.signIn')}
        </button>
        {showAuth && <AuthModal onClose={() => setShowAuth(false)} />}
      </>
    );
  }

  return (
    <div className={styles.loggedIn}>
      <span className={styles.email}>{user.email}</span>
      <button className={styles.link} type="button" onClick={onOpenDocuments}>
        {t('masthead.myDocuments')}
      </button>
      <button className={styles.link} type="button" onClick={() => void logout()}>
        {t('masthead.signOut')}
      </button>
    </div>
  );
}
