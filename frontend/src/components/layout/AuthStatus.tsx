import { useState } from 'react';
import { AuthModal } from '../auth/AuthModal';
import { useAuth } from '../../contexts/useAuth';
import { DocumentsModal } from '../documents/DocumentsModal';
import styles from './AuthStatus.module.css';

/** Sign-in control in the masthead (Feature #5) — logged out shows "Sign
 * in"; logged in shows the account email plus "My documents" and "Sign
 * out". Deliberately not a route: this app has one page, and every other
 * secondary flow (consent, draft letter) is already a modal here. */
export function AuthStatus() {
  const { user, loading, logout } = useAuth();
  const [showAuth, setShowAuth] = useState(false);
  const [showDocuments, setShowDocuments] = useState(false);

  if (loading) return null;

  if (!user) {
    return (
      <>
        <button className={styles.signIn} type="button" onClick={() => setShowAuth(true)}>
          Sign in
        </button>
        {showAuth && <AuthModal onClose={() => setShowAuth(false)} />}
      </>
    );
  }

  return (
    <div className={styles.loggedIn}>
      <span className={styles.email}>{user.email}</span>
      <button className={styles.link} type="button" onClick={() => setShowDocuments(true)}>
        My documents
      </button>
      <button className={styles.link} type="button" onClick={() => void logout()}>
        Sign out
      </button>
      {showDocuments && <DocumentsModal onClose={() => setShowDocuments(false)} />}
    </div>
  );
}
