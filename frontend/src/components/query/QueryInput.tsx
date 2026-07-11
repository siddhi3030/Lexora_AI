import styles from './QueryInput.module.css';

interface QueryInputProps {
  value: string;
  onChange: (value: string) => void;
  onSubmit: () => void;
  loading: boolean;
}

export function QueryInput({ value, onChange, onSubmit, loading }: QueryInputProps) {
  const canSubmit = !loading && value.trim().length > 0;

  return (
    <form
      className={styles.form}
      onSubmit={(e) => {
        e.preventDefault();
        if (canSubmit) onSubmit();
      }}
    >
      <label className={styles.label} htmlFor="query">
        Your question
      </label>
      <textarea
        id="query"
        className={styles.textarea}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder="e.g. My landlord is refusing to return my security deposit — what are my rights?"
        rows={3}
        disabled={loading}
      />
      <div className={styles.row}>
        <p className={styles.hint}>
          India only · consumer questions · answers cite official sources — general information, not
          legal advice
        </p>
        <button className={styles.submit} type="submit" disabled={!canSubmit}>
          {loading ? 'Working…' : 'Get sourced answer'}
        </button>
      </div>
    </form>
  );
}
