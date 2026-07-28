import { useState } from 'react';
import { Outlet } from 'react-router';
import { DocumentsModal } from '../documents/DocumentsModal';
import { Masthead } from './Masthead';
import styles from './AppLayout.module.css';

/**
 * AppLayout's twin, minus its "login required for any part of the app"
 * gate — same Masthead/DocumentsModal shell (reused, not duplicated
 * markup), styled with AppLayout's own CSS module rather than a forked
 * copy. Exists because Document Scan & Risk Flagging is explicitly
 * anonymous/no-login by design: nesting its route under AppLayout would
 * silently apply that gate and make the feature unreachable without an
 * account, contradicting its own scope. AuthStatus/Masthead already
 * render correctly for a logged-out visitor (that's exactly what
 * AppLayout's gate normally pre-empts), so no new logged-out-state
 * handling was needed here — just skipping the gate itself.
 */
export function PublicLayout() {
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
