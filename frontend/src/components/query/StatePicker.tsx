import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { INDIAN_STATES } from '../../data/indianStates';
import styles from './StatePicker.module.css';

/**
 * Jurisdiction-capture step: shown before answering a state-dependent
 * question when no state is recognizable in the query text.
 */
export function StatePicker({ onPick }: { onPick: (state: string) => void }) {
  const { t } = useTranslation();
  const [selected, setSelected] = useState('');

  return (
    <form
      className={styles.card}
      onSubmit={(e) => {
        e.preventDefault();
        if (selected) onPick(selected);
      }}
    >
      <label className={styles.label} htmlFor="state-picker">
        {t('statePicker.label')}
      </label>
      <select
        id="state-picker"
        className={styles.select}
        value={selected}
        onChange={(e) => setSelected(e.target.value)}
      >
        <option value="" disabled>
          {t('statePicker.placeholder')}
        </option>
        {INDIAN_STATES.map((state) => (
          <option key={state} value={state}>
            {state}
          </option>
        ))}
      </select>
      <div className={styles.footer}>
        <span className={styles.note}>{t('statePicker.note')}</span>
        <button className={styles.continue} type="submit" disabled={!selected}>
          {t('statePicker.continue')}
        </button>
      </div>
    </form>
  );
}
