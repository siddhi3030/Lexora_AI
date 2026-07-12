import type { AbstainReason } from '../../types/answer';
import styles from './ErrorState.module.css';

/**
 * Two real outcomes share this card rather than getting separate
 * components (Phase 9: no Phase 3 UI state existed for backend
 * abstention, and the kickoff's instruction was to reuse what's there
 * rather than invent a new one — this component's own original docstring
 * already described its purpose as "nothing was retrieved, so there's no
 * answer to show", which is exactly what abstention is too):
 *
 * - `network`: the request itself failed — nothing was retrieved because
 *   the connection/backend didn't respond. Genuinely alarming (risk-red).
 * - `abstained`: the request succeeded, but Lexora's retrieval didn't find
 *   confident-enough sources to answer honestly — a correct, deliberate
 *   "we don't know" per 06_COMPLIANCE_SAFETY_CHECKLIST.md's abstention
 *   gate, not a malfunction. Calm gold treatment, not red, matching
 *   EscalationScreen's precedent that a non-error outcome shouldn't look
 *   like one.
 */

const ABSTAIN_COPY: Record<AbstainReason, { heading: string; text: string }> = {
  insufficient_retrieval_confidence: {
    heading: 'Not confident enough to answer',
    text: "Lexora's official sources don't cover this clearly enough to answer safely — showing a guess would be worse than saying so. Try adding more detail (your state, the specific issue, or a section number if you have one), or contact your Legal Services Authority if it's urgent.",
  },
  no_candidates_retrieved: {
    heading: "Lexora doesn't have a source for this",
    text: "None of Lexora's ingested official sources are relevant to this question — it may be outside what's currently covered. Try rephrasing, or contact your Legal Services Authority for help.",
  },
  citation_verification_failed: {
    heading: "Couldn't verify a reliable answer",
    text: "Lexora found possibly-relevant sources but couldn't verify an exact quote to support an answer, so nothing is shown rather than risk an inaccurate citation. Try rephrasing your question.",
  },
};

interface ErrorStateProps {
  onRetry: () => void;
  variant?: 'network' | 'abstained';
  abstainReason?: AbstainReason;
}

export function ErrorState({ onRetry, variant = 'network', abstainReason }: ErrorStateProps) {
  const copy =
    variant === 'abstained' && abstainReason
      ? ABSTAIN_COPY[abstainReason]
      : {
          heading: 'Couldn’t reach Lexora’s sources',
          text: 'The request failed before anything was retrieved, so there’s no answer to show — and no partial one to double-check. Your question is fine; the connection wasn’t. Try again in a moment.',
        };

  return (
    <div className={styles.card} data-variant={variant} role="alert">
      <h2 className={styles.heading}>{copy.heading}</h2>
      <p className={styles.text}>{copy.text}</p>
      <button className={styles.retry} type="button" onClick={onRetry}>
        Try again
      </button>
    </div>
  );
}
