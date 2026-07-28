import { useTranslation } from 'react-i18next';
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

const ABSTAIN_KEYS: Record<AbstainReason, { heading: string; text: string }> = {
  insufficient_retrieval_confidence: {
    heading: 'error.abstainInsufficientHeading',
    text: 'error.abstainInsufficientText',
  },
  no_candidates_retrieved: {
    heading: 'error.abstainNoCandidatesHeading',
    text: 'error.abstainNoCandidatesText',
  },
  citation_verification_failed: {
    heading: 'error.abstainCitationFailedHeading',
    text: 'error.abstainCitationFailedText',
  },
};

interface ErrorStateProps {
  onRetry: () => void;
  variant?: 'network' | 'abstained';
  abstainReason?: AbstainReason;
}

export function ErrorState({ onRetry, variant = 'network', abstainReason }: ErrorStateProps) {
  const { t } = useTranslation();
  const keys =
    variant === 'abstained' && abstainReason
      ? ABSTAIN_KEYS[abstainReason]
      : { heading: 'error.networkHeading', text: 'error.networkText' };

  return (
    <div className={styles.card} data-variant={variant} role="alert">
      <h2 className={styles.heading}>{t(keys.heading)}</h2>
      <p className={styles.text}>{t(keys.text)}</p>
      <button className={styles.retry} type="button" onClick={onRetry}>
        {t('error.retry')}
      </button>
    </div>
  );
}
