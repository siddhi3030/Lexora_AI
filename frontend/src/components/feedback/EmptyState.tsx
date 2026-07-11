import styles from './EmptyState.module.css';

/**
 * First-run state (not specified in the mockup — see Phase 2 report).
 * Sets scope and trust expectations before the first query, and the example
 * prompts double as triggers for each of the three mock scenarios.
 */
const EXAMPLES = [
  'My landlord won’t return my security deposit (Maharashtra)',
  'An online store refuses to refund a defective phone',
  'I received a criminal summons — what should I do?',
];

export function EmptyState({ onExample }: { onExample: (query: string) => void }) {
  return (
    <div className={styles.wrap}>
      <h2 className={styles.heading}>Legal information for India, with sources you can check.</h2>
      <p className={styles.text}>
        Ask a consumer-law question in plain language. Answers cite official sources — statutes,
        judgments, gazette notifications — and say clearly when a question needs a licensed advocate
        instead.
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
