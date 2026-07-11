import styles from './EmptyState.module.css';

/**
 * First-run state (no equivalent exists in the mockup — kept from Phase 2,
 * restyled to the reconciled tokens). The examples double as triggers for
 * the mock scenarios; the first deliberately names no state so it
 * exercises the jurisdiction-capture flow.
 */
const EXAMPLES = [
  'My landlord won’t return my security deposit',
  'An online store refuses to refund a defective phone',
  'I received a criminal summons — what should I do?',
];

export function EmptyState({ onExample }: { onExample: (query: string) => void }) {
  return (
    <div className={styles.wrap}>
      <h2 className={styles.heading}>Legal information for India, with sources you can check.</h2>
      <p className={styles.text}>
        Ask a consumer-law question in plain language. Answers cite official sources — and say
        clearly when a question needs a licensed advocate instead.
      </p>
      <p className={styles.examplesLabel}>Try one of these</p>
      <div className={styles.examples}>
        {EXAMPLES.map((example) => (
          <button
            key={example}
            type="button"
            className={styles.example}
            onClick={() => onExample(example)}
          >
            {example}
          </button>
        ))}
      </div>
    </div>
  );
}
