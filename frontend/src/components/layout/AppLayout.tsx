import { Outlet } from 'react-router';
import { Masthead } from './Masthead';
import styles from './AppLayout.module.css';

export function AppLayout() {
  return (
    <>
      <Masthead />
      <main className={styles.main}>
        <Outlet />
      </main>
    </>
  );
}
