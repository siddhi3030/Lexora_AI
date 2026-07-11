import type { AnswerObject } from '../../types/answer';
import { ConfidenceMeter } from './ConfidenceMeter';
import { DisclaimerFooter } from './DisclaimerFooter';
import { EscalationNotice } from './EscalationNotice';
import { JurisdictionBadge } from './JurisdictionBadge';
import { LimitationsList } from './LimitationsList';
import { NextSteps } from './NextSteps';
import { SourceCard } from './SourceCard';
import styles from './AnswerCard.module.css';

export function AnswerCard({ answer }: { answer: AnswerObject }) {
  const escalated = answer.escalation_required;

  return (
    <section className={styles.card} aria-label="Answer">
      <div className={styles.header}>
        <JurisdictionBadge jurisdiction={answer.jurisdiction} />
        <ConfidenceMeter confidence={answer.jurisdiction.confidence} />
      </div>

      <div className={styles.body}>
        <div className={styles.tags}>
          {answer.issue_tags.map((tag) => (
            <span key={tag} className={styles.tag}>
              {tag}
            </span>
          ))}
        </div>

        {escalated ? (
          <EscalationNotice summary={answer.summary} />
        ) : (
          <p className={styles.summary}>{answer.summary}</p>
        )}

        {!escalated && answer.sources.length > 0 && (
          <div className={styles.section}>
            <h3 className={styles.sectionTitle}>Sources ({answer.sources.length})</h3>
            <div className={styles.sources}>
              {answer.sources.map((source) => (
                <SourceCard key={source.source_id} source={source} />
              ))}
            </div>
          </div>
        )}

        <div className={styles.section}>
          <h3 className={styles.sectionTitle}>{escalated ? 'What to do instead' : 'Next steps'}</h3>
          <NextSteps steps={answer.next_steps} />
        </div>

        <div className={styles.section}>
          <h3 className={styles.sectionTitle}>Limitations</h3>
          <LimitationsList limitations={answer.limitations} />
        </div>
      </div>

      <DisclaimerFooter riskLevel={answer.risk_level} answerId={answer.answer_id} />
    </section>
  );
}
