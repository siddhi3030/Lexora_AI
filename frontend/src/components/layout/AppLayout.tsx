import { Outlet } from 'react-router';
import { AuthModal } from '../auth/AuthModal';
import { DocumentsModal } from '../documents/DocumentsModal';
import { useAuth } from '../../contexts/useAuth';
import { Masthead } from './Masthead';
import { useState } from 'react';
import styles from './AppLayout.module.css';

/**
 * Login required for any part of the app — a deliberate reversal of
 * Feature #5's original design (public search stayed open). Enforced
 * only here, at the frontend routing root: an unauthenticated visitor
 * gets AuthModal (reused as-is, not rebuilt — `showCancel={false}` since
 * there's nothing behind it to cancel back to) and nothing else, no
 * matter what route they hit, since this is the single layout every
 * route renders through. The backend's query endpoints are deliberately
 * untouched — they still work for a logged-out caller if reached
 * directly; this is a product/UX gate, not a new security boundary
 * (Feature #5's document isolation remains the real one).
 */
export function AppLayout() {
  const { user, loading } = useAuth();
  const [showDocuments, setShowDocuments] = useState(false);

  if (loading) return null;

  if (!user) {
    return <AuthModal onClose={() => {}} showCancel={false} />;
  }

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
