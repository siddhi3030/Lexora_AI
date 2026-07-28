import { useTranslation } from 'react-i18next';
import styles from './LoadingState.module.css';

export function LoadingState({ state }: { state?: string | null }) {
  const { t } = useTranslation();
  return (
    <div className={styles.panel} role="status">
      <div className={styles.heading}>
        <span className={styles.spinner} aria-hidden="true" />
        <div>
          <p>{t('loading.heading')}</p>
          <span>
            {state ? t('loading.searchingState', { state }) : t('loading.searchingOfficial')}
          </span>
        </div>
      </div>
      <ul className={styles.steps}>
        <li>{t('loading.stepDetecting')}</li>
        <li>{t('loading.stepSearching')}</li>
        <li>{t('loading.stepFinding')}</li>
        <li className={styles.active}>{t('loading.stepPreparing')}</li>
      </ul>
    </div>
  );
}
