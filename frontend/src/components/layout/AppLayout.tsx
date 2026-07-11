import { Outlet } from 'react-router';
import { Masthead } from './Masthead';
import styles from './AppLayout.module.css';

export function AppLayout() {
  return (
    <div className={styles.page}>
      <Masthead />
      <main>
        <Outlet />
      </main>
    </div>
  );
}
