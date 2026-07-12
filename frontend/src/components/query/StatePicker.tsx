import { useState } from 'react';
import { INDIAN_STATES } from '../../data/indianStates';
import styles from './StatePicker.module.css';

/**
 * Jurisdiction-capture step: shown before answering a state-dependent
 * question when no state is recognizable in the query text.
 */
export function StatePicker({ onPick }: { onPick: (state: string) => void }) {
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
        Which state does this concern? Rules for this kind of question vary by state.
      </label>
      <select
        id="state-picker"
        className={styles.select}
        value={selected}
        onChange={(e) => setSelected(e.target.value)}
      >
        <option value="" disabled>
          Choose a state or union territory…
        </option>
        {INDIAN_STATES.map((state) => (
          <option key={state} value={state}>
            {state}
          </option>
        ))}
      </select>
      <div className={styles.footer}>
        <span className={styles.note}>
          If you’re not sure, pick where the property or issue is located.
        </span>
        <button className={styles.continue} type="submit" disabled={!selected}>
          Continue
        </button>
      </div>
    </form>
  );
}
