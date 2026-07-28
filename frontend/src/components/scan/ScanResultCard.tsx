import { useTranslation } from 'react-i18next';
import type { StandardAnswer } from '../../types/answer';
import { DisclaimerFooter } from '../answer/DisclaimerFooter';
import { JurisdictionBadge } from '../answer/JurisdictionBadge';
import { LimitationsList } from '../answer/LimitationsList';
import { RiskFlagCard } from './RiskFlagCard';
import styles from './ScanResultCard.module.css';

function FactRow({ label, values }: { label: string; values: string[] }) {
  if (values.length === 0) return null;
  return (
    <div className={styles.factRow}>
      <span className={styles.factLabel}>{label}</span>
      <span className={styles.factValues}>{values.join(' · ')}</span>
    </div>
  );
}

/**
 * Document Scan & Risk Flagging's results view — a distinct layout from
 * AnswerCard (query Q&A's summary/sources/next-steps shape doesn't fit
 * facts+flags), but reuses JurisdictionBadge, LimitationsList, and
 * DisclaimerFooter directly, and every citation is rendered through the
 * existing SourceCard (see RiskFlagCard.tsx) — never a new citation
 * component. Only ever rendered for the non-escalation StandardAnswer
 * branch; EscalationScreen (unmodified) handles the escalation branch.
 *
 * `document_facts`/`answer.summary`/each flag's `concern` are
 * backend-generated content — translated for display server-side in
 * Phase B, not here; this component just renders whatever language they
 * arrive in. Only the static section labels are localized in Phase A.
 */
export function ScanResultCard({ answer }: { answer: StandardAnswer }) {
  const { t } = useTranslation();
  const facts = answer.document_facts;

  return (
    <section className={styles.result} aria-label={t('scan.resultSectionLabel')}>
      <div className={styles.strip}>
        <JurisdictionBadge jurisdiction={answer.jurisdiction} />
      </div>

      {facts && (
        <div className={styles.factsCard}>
          <span className={styles.sectionLabel}>{facts.document_type}</span>
          <p className={styles.summary}>{answer.summary}</p>
          <FactRow label={t('scan.parties')} values={facts.parties} />
          <FactRow label={t('scan.keyDates')} values={facts.key_dates} />
          <FactRow label={t('scan.amounts')} values={facts.amounts} />
          <FactRow label={t('scan.deadlines')} values={facts.deadlines} />
        </div>
      )}

      <span className={styles.sectionLabel}>
        {answer.risk_flags.length > 0
          ? t('scan.flaggedClausesCount', { count: answer.risk_flags.length })
          : t('scan.flaggedClauses')}
      </span>
      {answer.risk_flags.length > 0 ? (
        answer.risk_flags.map((flag, i) => (
          <RiskFlagCard key={`${flag.citation.source_id}-${i}`} flag={flag} />
        ))
      ) : (
        <p className={styles.noFlags}>{t('scan.noFlags')}</p>
      )}

      <LimitationsList limitations={answer.limitations} />
      <DisclaimerFooter riskLevel={answer.risk_level} />
    </section>
  );
}
