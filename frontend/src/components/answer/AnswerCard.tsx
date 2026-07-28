import { useTranslation } from 'react-i18next';
import type { LexoraAnswer } from '../../types/answer';
import { ConfidenceMeter, ConfidencePill } from './ConfidenceMeter';
import { DisclaimerFooter } from './DisclaimerFooter';
import { EscalationScreen } from './EscalationScreen';
import { JurisdictionBadge } from './JurisdictionBadge';
import { LimitationsList } from './LimitationsList';
import { NextSteps } from './NextSteps';
import { SourceCard } from './SourceCard';
import styles from './AnswerCard.module.css';

/**
 * Renders a LexoraAnswer. The escalation variant is a genuinely different
 * shape (no summary/sources/next_steps) and gets its own screen; the
 * standard variant is the mockup's flat answer flow: jurisdiction strip →
 * summary → sources → confidence meter → limitations → next steps →
 * disclaimer, rendered directly on the page (source cards are the only
 * raised surfaces).
 */
export function AnswerCard({ answer }: { answer: LexoraAnswer }) {
  const { t } = useTranslation();
  if (answer.escalation_required) {
    return <EscalationScreen answer={answer} />;
  }

  return (
    <section className={styles.answer} aria-label={t('answer.answerSectionLabel')}>
      <div className={styles.strip}>
        <JurisdictionBadge jurisdiction={answer.jurisdiction} />
        <ConfidencePill confidence={answer.jurisdiction.confidence} />
      </div>

      <p className={styles.summary}>{answer.summary}</p>

      {answer.sources.length > 0 && (
        <>
          <span className={styles.sectionLabel}>{t('answer.sources')}</span>
          {answer.sources.map((source) => (
            <SourceCard key={source.source_id} source={source} />
          ))}
          <ConfidenceMeter
            confidence={answer.jurisdiction.confidence}
            sourceCount={answer.sources.length}
          />
        </>
      )}

      <LimitationsList limitations={answer.limitations} />
      <NextSteps steps={answer.next_steps} />
      <DisclaimerFooter riskLevel={answer.risk_level} />
    </section>
  );
}
