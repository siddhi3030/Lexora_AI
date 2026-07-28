import { useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { scanDocument } from '../api/scanService';
import { EscalationScreen } from '../components/answer/EscalationScreen';
import { ErrorState } from '../components/feedback/ErrorState';
import { LoadingState } from '../components/feedback/LoadingState';
import { DocumentScanConsentNotice } from '../components/scan/DocumentScanConsentNotice';
import { DocumentScanUpload } from '../components/scan/DocumentScanUpload';
import { ScanResultCard } from '../components/scan/ScanResultCard';
import { StatePicker } from '../components/query/StatePicker';
import type { AbstainReason, LexoraAnswer } from '../types/answer';
import styles from './DocumentScanPage.module.css';

const CONSENT_KEY = 'lexora_scan_consent_ack';

/**
 * Maps all four GenerationOutcome branches to their own visual state,
 * the same convention routes/HomePage.tsx uses for /api/query: needs_state
 * -> StatePicker, abstained -> ErrorState's abstained variant, answer
 * (escalation_required) -> EscalationScreen (unmodified, already generic
 * over any EscalationAnswer), answer (standard) -> ScanResultCard (this
 * feature's own results view). No generic error screen stands in for a
 * decision the system made correctly — only a genuine request failure
 * (network, 5xx) reaches ErrorState's default 'network' variant.
 */
type Phase = 'idle' | 'awaiting_state' | 'loading' | 'answered' | 'abstained' | 'error';

export function DocumentScanPage() {
  const { t, i18n } = useTranslation();
  const [phase, setPhase] = useState<Phase>('idle');
  const [answer, setAnswer] = useState<LexoraAnswer | null>(null);
  const [abstainReason, setAbstainReason] = useState<AbstainReason | null>(null);
  const [consented, setConsented] = useState(() => sessionStorage.getItem(CONSENT_KEY) === 'true');
  const [pendingFile, setPendingFile] = useState<File | null>(null);
  const lastRun = useRef<{ file: File; state?: string } | null>(null);

  const run = (file: File, stateOverride?: string) => {
    lastRun.current = { file, state: stateOverride };
    setPhase('loading');
    setAnswer(null);
    setAbstainReason(null);

    scanDocument(file, {
      consentConfirmed: true,
      stateOverride,
      preferredLanguage: i18n.resolvedLanguage === 'hi' ? 'hi' : 'en',
    })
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
        setPhase('answered');
      })
      .catch(() => {
        setPhase('error');
      });
  };

  const submit = (file: File) => {
    if (!consented) {
      setPendingFile(file);
      return;
    }
    run(file);
  };

  const handleConsentAcknowledge = () => {
    sessionStorage.setItem(CONSENT_KEY, 'true');
    setConsented(true);
    if (pendingFile) {
      run(pendingFile);
      setPendingFile(null);
    }
  };

  return (
    <div className={styles.flow}>
      {pendingFile && !consented && (
        <DocumentScanConsentNotice onAcknowledge={handleConsentAcknowledge} />
      )}

      <section className={styles.hero} aria-labelledby="scan-heading">
        <p className={styles.eyebrow}>{t('scan.eyebrow')}</p>
        <h2 id="scan-heading">{t('scan.heading')}</h2>
        <p className={styles.heroCopy}>{t('scan.heroCopy')}</p>
      </section>

      <DocumentScanUpload onSubmit={submit} loading={phase === 'loading'} />

      {phase === 'awaiting_state' && (
        <StatePicker onPick={(state) => lastRun.current && run(lastRun.current.file, state)} />
      )}
      {phase === 'loading' && <LoadingState />}
      {phase === 'abstained' && (
        <ErrorState
          variant="abstained"
          abstainReason={abstainReason ?? undefined}
          onRetry={() => lastRun.current && run(lastRun.current.file, lastRun.current.state)}
        />
      )}
      {phase === 'error' && (
        <ErrorState
          onRetry={() => lastRun.current && run(lastRun.current.file, lastRun.current.state)}
        />
      )}
      {phase === 'answered' && answer && (
        <>
          {answer.escalation_required ? (
            <EscalationScreen answer={answer} />
          ) : (
            <ScanResultCard answer={answer} />
          )}
        </>
      )}
    </div>
  );
}
