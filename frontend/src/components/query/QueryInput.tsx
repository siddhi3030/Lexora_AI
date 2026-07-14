import styles from './QueryInput.module.css';

interface QueryInputProps {
  value: string;
  onChange: (value: string) => void;
  onSubmit: () => void;
  loading: boolean;
  /** Feature #5: only rendered when the caller passes a logged-in user. */
  showPersonalDocsToggle?: boolean;
  includePersonalDocuments?: boolean;
  onIncludePersonalDocumentsChange?: (value: boolean) => void;
}

export function QueryInput({
  value,
  onChange,
  onSubmit,
  loading,
  showPersonalDocsToggle = false,
  includePersonalDocuments = false,
  onIncludePersonalDocumentsChange,
}: QueryInputProps) {
  const canSubmit = !loading && value.trim().length > 0;

  return (
    <form
      className={styles.card}
      onSubmit={(e) => {
        e.preventDefault();
        if (canSubmit) onSubmit();
      }}
    >
      <label className={styles.label} htmlFor="query">
        Describe your situation
      </label>
      <textarea
        id="query"
        className={styles.textarea}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder="e.g. My landlord in Mumbai is not returning my ₹50,000 security deposit. What can I do?"
        rows={3}
        disabled={loading}
      />
      {showPersonalDocsToggle && (
        <label className={styles.toggleRow}>
          <input
            type="checkbox"
            checked={includePersonalDocuments}
            onChange={(e) => onIncludePersonalDocumentsChange?.(e.target.checked)}
            disabled={loading}
          />
          Include my uploaded documents in this search
        </label>
      )}
      <div className={styles.footer}>
        <span className={styles.hint}>
          Lexora will ask for your state if it isn’t clear from what you write.
        </span>
        <button className={styles.primary} type="submit" disabled={!canSubmit}>
          {loading ? 'Working…' : 'Ask Lexora'}
        </button>
      </div>
    </form>
  );
}
