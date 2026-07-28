import { useState } from 'react';
import { Outlet } from 'react-router';
import { DocumentsModal } from '../documents/DocumentsModal';
import { Masthead } from './Masthead';
import styles from './AppLayout.module.css';

/**
 * Public search stays open for everyone — Feature #5's original design.
 * Login only gates personal-document features, reached via AuthStatus's
 * own "My documents" entry point (Masthead -> AuthStatus -> onOpenDocuments),
 * never a route-level gate: this layout renders every route unconditionally.
 */
export function AppLayout() {
  const [showDocuments, setShowDocuments] = useState(false);

  return (
    <div className={styles.page}>
      <div className={styles.header}>
        <Masthead onOpenDocuments={() => setShowDocuments(true)} />
      </div>
      <main className={styles.content}>
        <Outlet />
      </main>
      {showDocuments && <DocumentsModal onClose={() => setShowDocuments(false)} />}
    </div>
  );
}
