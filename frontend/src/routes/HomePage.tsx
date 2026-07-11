import { useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router';
import { AnswerCard } from '../components/answer/AnswerCard';
import { EmptyState } from '../components/feedback/EmptyState';
import { ErrorState } from '../components/feedback/ErrorState';
import { LoadingState } from '../components/feedback/LoadingState';
import { QueryInput } from '../components/query/QueryInput';
import { StatePicker } from '../components/query/StatePicker';
import { fetchMockAnswer, planQuery } from '../mock/answerService';
import { detectState } from '../mock/indianStates';
import type { LexoraAnswer } from '../types/answer';
import styles from './HomePage.module.css';

type Phase = 'idle' | 'awaiting_state' | 'loading' | 'answered' | 'error';

export function HomePage() {
  const [query, setQuery] = useState('');
  const [phase, setPhase] = useState<Phase>('idle');
  const [answer, setAnswer] = useState<LexoraAnswer | null>(null);
  const [loadingStateName, setLoadingStateName] = useState<string | null>(null);
  const [searchParams] = useSearchParams();
  const autoSubmitted = useRef(false);
  // Captured at submit time so edits to the textarea while the picker or a
  // retry is showing don't change what actually runs.
  const lastRun = useRef<{ query: string; state?: string }>({ query: '' });

  const run = (q: string, stateOverride?: string) => {
    lastRun.current = { query: q, state: stateOverride };
    setLoadingStateName(stateOverride ?? detectState(q));
    setPhase('loading');
    setAnswer(null);
    fetchMockAnswer(q, stateOverride)
      .then((result) => {
        setAnswer(result);
        setPhase('answered');
      })
      .catch(() => {
        setPhase('error');
      });
  };

  const submit = (q: string) => {
    const plan = planQuery(q);
    if (plan.kind === 'needs_state') {
      lastRun.current = { query: q };
      setAnswer(null);
      setPhase('awaiting_state');
      return;
    }
    run(q);
  };

  const handleExample = (example: string) => {
    setQuery(example);
    submit(example);
  };

  // Dev/testing trigger: /?q=… pre-fills and submits, so every state of the
  // flow is reachable from a URL (used by the headless screenshot checks).
  useEffect(() => {
    const q = searchParams.get('q');
    if (q && !autoSubmitted.current) {
      autoSubmitted.current = true;
      setQuery(q);
      submit(q);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- submit is stable in practice; run once per mount
  }, [searchParams]);

  return (
    <div className={styles.flow}>
      <QueryInput
        value={query}
        onChange={setQuery}
        onSubmit={() => submit(query)}
        loading={phase === 'loading'}
      />

      {phase === 'idle' && <EmptyState onExample={handleExample} />}
      {phase === 'awaiting_state' && (
        <StatePicker onPick={(state) => run(lastRun.current.query, state)} />
      )}
      {phase === 'loading' && <LoadingState state={loadingStateName} />}
      {phase === 'error' && (
        <ErrorState onRetry={() => run(lastRun.current.query, lastRun.current.state)} />
      )}
      {phase === 'answered' && answer && (
        <div>
          <p className={styles.mockNotice}>
            Mock data · {answer.answer_id} · not real legal content
          </p>
          <AnswerCard answer={answer} />
        </div>
      )}
    </div>
  );
}
