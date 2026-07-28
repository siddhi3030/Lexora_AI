import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useSearchParams } from 'react-router';
import { submitQuery } from '../api/answerService';
import { AnswerCard } from '../components/answer/AnswerCard';
import { FollowupThread } from '../components/answer/FollowupThread';
import { ConsentNotice } from '../components/consent/ConsentNotice';
import { CoverageSidebar } from '../components/coverage/CoverageSidebar';
import { ErrorState } from '../components/feedback/ErrorState';
import { LoadingState } from '../components/feedback/LoadingState';
import { QueryInput } from '../components/query/QueryInput';
import { StatePicker } from '../components/query/StatePicker';
import { useAuth } from '../contexts/useAuth';
import { fetchMockAnswer, planQuery } from '../mock/answerService';
import { detectState } from '../mock/indianStates';
import type { AbstainReason, GenerationOutcome, LexoraAnswer } from '../types/answer';
import styles from './HomePage.module.css';

/**
 * Real backend is the default (Phase 9). `VITE_USE_MOCK_DATA=true` keeps the
 * Phase 2/3 mock path available for offline component work — see
 * frontend/README.md. The mock path never needs consent (it never calls a
 * real LLM provider) or the real state-capture semantics; everything below
 * that branches on `USE_MOCK` exists only to keep that dev path alive.
 */
const USE_MOCK = import.meta.env.VITE_USE_MOCK_DATA === 'true';

const CONSENT_KEY = 'lexora_consent_ack';

type Phase = 'idle' | 'awaiting_state' | 'loading' | 'answered' | 'abstained' | 'error';

export function HomePage() {
  const { t, i18n } = useTranslation();
  const { user } = useAuth();
  const [query, setQuery] = useState('');
  const [phase, setPhase] = useState<Phase>('idle');
  const [answer, setAnswer] = useState<LexoraAnswer | null>(null);
  // The exact query text that produced `answer` — separate from the live
  // `query` textarea state (which the user may go on editing) and from
  // `lastRun` (a ref, unsafe to read during render). Feature #4 needs
  // this to seed a follow-up conversation with the real first exchange.
  const [answeredQuery, setAnsweredQuery] = useState('');
  const [abstainReason, setAbstainReason] = useState<AbstainReason | null>(null);
  const [loadingStateName, setLoadingStateName] = useState<string | null>(null);
  const [includePersonalDocuments, setIncludePersonalDocuments] = useState(false);
  const [consented, setConsented] = useState(
    () => USE_MOCK || sessionStorage.getItem(CONSENT_KEY) === 'true',
  );
  // Holds a query that was submitted before consent was acknowledged, so it
  // can run the moment ConsentNotice's callback fires.
  const [pendingQuery, setPendingQuery] = useState<{ query: string; state?: string } | null>(null);
  const [searchParams] = useSearchParams();
  const autoSubmitted = useRef(false);
  // Captured at submit time so edits to the textarea while the picker or a
  // retry is showing don't change what actually runs.
  const lastRun = useRef<{ query: string; state?: string }>({ query: '' });

  const run = (q: string, stateOverride?: string) => {
    lastRun.current = { query: q, state: stateOverride };
    setLoadingStateName(stateOverride ?? (USE_MOCK ? detectState(q) : null));
    setPhase('loading');
    setAnswer(null);
    setAbstainReason(null);

    const outcomePromise: Promise<GenerationOutcome> = USE_MOCK
      ? fetchMockAnswer(q, stateOverride).then((a) => ({
          kind: 'answer',
          abstain_reason: null,
          answer: a,
        }))
      : submitQuery(q, {
          consentConfirmed: true,
          stateOverride,
          includePersonalDocuments: user ? includePersonalDocuments : false,
          preferredLanguage: i18n.resolvedLanguage === 'hi' ? 'hi' : 'en',
        });

    outcomePromise
      .then((outcome) => {
        if (outcome.kind === 'needs_state') {
          setPhase('awaiting_state');
          return;
        }
        if (outcome.kind === 'abstained') {
          setAbstainReason(outcome.abstain_reason);
          setPhase('abstained');
          return;
        }
        setAnswer(outcome.answer);
        setAnsweredQuery(q);
        setPhase('answered');
      })
      .catch(() => {
        setPhase('error');
      });
  };

  const submit = (q: string) => {
    if (USE_MOCK) {
      const plan = planQuery(q);
      if (plan.kind === 'needs_state') {
        lastRun.current = { query: q };
        setAnswer(null);
        setPhase('awaiting_state');
        return;
      }
      run(q);
      return;
    }

    // Real path: the backend's state check is authoritative and free (no
    // LLM call) — just send the query and let `needs_state` come back if
    // it's ambiguous, rather than guessing client-side first.
    if (!consented) {
      setPendingQuery({ query: q });
      return;
    }
    run(q);
  };

  const handleConsentAcknowledge = () => {
    sessionStorage.setItem(CONSENT_KEY, 'true');
    setConsented(true);
    if (pendingQuery) {
      run(pendingQuery.query, pendingQuery.state);
      setPendingQuery(null);
    }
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
      {pendingQuery && !consented && <ConsentNotice onAcknowledge={handleConsentAcknowledge} />}

      <div className={styles.layout}>
        <CoverageSidebar />
        <div className={styles.mainContent}>
          <section className={styles.hero} aria-labelledby="legal-assistant-heading">
            <div>
              <p className={styles.eyebrow}>{t('query.heroEyebrow')}</p>
              <h2 id="legal-assistant-heading">{t('query.heroHeading')}</h2>
              <p className={styles.heroCopy}>{t('query.heroCopy')}</p>
            </div>
            <ul className={styles.trustBadges} aria-label={t('query.trustBadgesLabel')}>
              <li>{t('query.trustOfficialSources')}</li>
              <li>{t('query.trustSectionCitations')}</li>
              <li>{t('query.trustAiResearch')}</li>
            </ul>
          </section>
          <QueryInput
            value={query}
            onChange={setQuery}
            onSubmit={() => submit(query)}
            loading={phase === 'loading'}
            showPersonalDocsToggle={!USE_MOCK && !!user}
            includePersonalDocuments={includePersonalDocuments}
            onIncludePersonalDocumentsChange={setIncludePersonalDocuments}
          />

          {phase === 'awaiting_state' && (
            <StatePicker onPick={(state) => run(lastRun.current.query, state)} />
          )}
          {phase === 'loading' && <LoadingState state={loadingStateName} />}
          {phase === 'abstained' && (
            <ErrorState
              variant="abstained"
              abstainReason={abstainReason ?? undefined}
              onRetry={() => run(lastRun.current.query, lastRun.current.state)}
            />
          )}
          {phase === 'error' && (
            <ErrorState onRetry={() => run(lastRun.current.query, lastRun.current.state)} />
          )}
          {phase === 'answered' && answer && (
            <div>
              {USE_MOCK && (
                <p className={styles.mockNotice}>
                  {t('query.mockNotice', { answerId: answer.answer_id })}
                </p>
              )}
              <AnswerCard answer={answer} />
              {!USE_MOCK && user && (
                <FollowupThread
                  seedQuery={answeredQuery}
                  seedOutcome={{ kind: 'answer', abstain_reason: null, answer }}
                />
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
