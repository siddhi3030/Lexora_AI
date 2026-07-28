import { useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { createConversation, submitFollowup } from '../../api/conversationsService';
import { StatePicker } from '../query/StatePicker';
import { ErrorState } from '../feedback/ErrorState';
import { LoadingState } from '../feedback/LoadingState';
import type { GenerationOutcome } from '../../types/answer';
import { AnswerCard } from './AnswerCard';
import styles from './FollowupThread.module.css';

interface Turn {
  query: string;
  outcome: GenerationOutcome;
}

/**
 * Feature #4 — follow-up questions within a thread, extending the
 * existing single-shot query UI rather than replacing it. Renders below
 * the original AnswerCard (HomePage.tsx), reusing AnswerCard/ErrorState/
 * StatePicker/LoadingState for each turn — no new answer-rendering
 * components, per the kickoff's instruction. Only mounted for a logged-in
 * user with a real (non-mock) answer already on screen: a conversation
 * needs an account to persist between requests.
 *
 * The conversation itself is created lazily, on the first follow-up, not
 * eagerly on mount — seeded with the original question/answer the parent
 * already has in hand (POST /api/conversations), so the very first
 * question in a thread still goes through the completely unmodified
 * /api/query exactly as it always has.
 */
export function FollowupThread({
  seedQuery,
  seedOutcome,
}: {
  seedQuery: string;
  seedOutcome: GenerationOutcome;
}) {
  const { t } = useTranslation();
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [turns, setTurns] = useState<Turn[]>([]);
  const [followupQuery, setFollowupQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [awaitingState, setAwaitingState] = useState(false);
  const lastFollowup = useRef('');

  const runFollowup = async (q: string, stateOverride?: string) => {
    lastFollowup.current = q;
    setLoading(true);
    setError(null);
    setAwaitingState(false);
    try {
      let convId = conversationId;
      if (!convId) {
        const { conversation_id } = await createConversation(seedQuery, seedOutcome);
        convId = conversation_id;
        setConversationId(convId);
      }
      const outcome = await submitFollowup(convId, q, { consentConfirmed: true, stateOverride });
      if (outcome.kind === 'needs_state') {
        setAwaitingState(true);
        return;
      }
      setTurns((prev) => [...prev, { query: q, outcome }]);
      setFollowupQuery('');
    } catch (err) {
      setError(err instanceof Error ? err.message : t('followup.genericError'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className={styles.thread}>
      {turns.map((turn, i) => (
        <div key={i} className={styles.turn}>
          <p className={styles.followupLabel}>{t('followup.label')}</p>
          <p className={styles.followupQuestion}>{turn.query}</p>
          {turn.outcome.kind === 'answer' && <AnswerCard answer={turn.outcome.answer} />}
          {turn.outcome.kind === 'abstained' && (
            <ErrorState
              variant="abstained"
              abstainReason={turn.outcome.abstain_reason}
              onRetry={() => void runFollowup(turn.query)}
            />
          )}
        </div>
      ))}

      {awaitingState && (
        <StatePicker onPick={(state) => void runFollowup(lastFollowup.current, state)} />
      )}

      {loading && <LoadingState />}

      {error && (
        <p className={styles.error} role="alert">
          {error}
        </p>
      )}

      <form
        className={styles.form}
        onSubmit={(e) => {
          e.preventDefault();
          if (followupQuery.trim() && !loading) void runFollowup(followupQuery);
        }}
      >
        <label className={styles.label} htmlFor="followup-query">
          {t('followup.askLabel')}
        </label>
        <textarea
          id="followup-query"
          className={styles.textarea}
          value={followupQuery}
          onChange={(e) => setFollowupQuery(e.target.value)}
          placeholder={t('followup.placeholder')}
          rows={2}
          disabled={loading}
        />
        <button
          className={styles.primary}
          type="submit"
          disabled={loading || !followupQuery.trim()}
        >
          {loading ? t('followup.asking') : t('followup.submit')}
        </button>
      </form>
    </div>
  );
}
