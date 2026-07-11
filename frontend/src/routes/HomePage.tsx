import { useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router';
import { AnswerCard } from '../components/answer/AnswerCard';
import { EmptyState } from '../components/feedback/EmptyState';
import { LoadingState } from '../components/feedback/LoadingState';
import { QueryInput } from '../components/query/QueryInput';
import { fetchMockAnswer } from '../mock/answerService';
import type { AnswerObject } from '../types/answer';
import styles from './HomePage.module.css';

type Status = 'idle' | 'loading' | 'answered';

export function HomePage() {
  const [query, setQuery] = useState('');
  const [status, setStatus] = useState<Status>('idle');
  const [answer, setAnswer] = useState<AnswerObject | null>(null);
  const [searchParams] = useSearchParams();
  const autoSubmitted = useRef(false);

  const submit = (q: string) => {
    setStatus('loading');
    setAnswer(null);
    void fetchMockAnswer(q).then((result) => {
      setAnswer(result);
      setStatus('answered');
    });
  };

  const handleExample = (example: string) => {
    setQuery(example);
    submit(example);
  };

  // Dev/testing trigger: /?q=… pre-fills and submits, so every mock scenario
  // is reachable from a URL (used by the headless screenshot checks too).
  useEffect(() => {
    const q = searchParams.get('q');
    if (q && !autoSubmitted.current) {
      autoSubmitted.current = true;
      setQuery(q);
      submit(q);
    }
  }, [searchParams]);

  return (
    <div className={styles.flow}>
      <QueryInput
        value={query}
        onChange={setQuery}
        onSubmit={() => submit(query)}
        loading={status === 'loading'}
      />

      {status === 'idle' && <EmptyState onExample={handleExample} />}
      {status === 'loading' && <LoadingState />}
      {status === 'answered' && answer && (
        <>
          <p className={styles.mockNotice}>
            Mock data — Phase 2 UI development · not real legal content
          </p>
          <AnswerCard answer={answer} />
        </>
      )}
    </div>
  );
}
