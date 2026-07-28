import { useTranslation } from 'react-i18next';
import type { EscalationAnswer, EscalationResource } from '../../types/answer';
import { JurisdictionBadge } from './JurisdictionBadge';
import styles from './EscalationScreen.module.css';

/**
 * What a consumer sees instead of an answer when a question is out of scope
 * or high-risk. Tone requirements (kickoff + compliance checklist §2):
 * reassuring and directive, never alarming, never framed as legal advice.
 * Deliberately calm palette — an out-of-scope question is not an error.
 *
 * Free/official channels render before commercial referral, per the schema
 * doc's next_steps ordering principle.
 *
 * `answer.escalation.message`/`resources[].name/contact/note` are
 * backend-authored English text (generation/escalation.py, a deterministic
 * template, not LLM output) — out of Phase A's translation scope, which
 * only covers StandardAnswer's summary/limitations/next_steps. Only the
 * static UI chrome around them (headline, section label, footer, resource
 * type labels) is localized here.
 */

const TYPE_LABEL_KEY: Record<EscalationResource['type'], string> = {
  legal_aid: 'escalation.typeLegalAid',
  licensed_counsel_referral: 'escalation.typeLicensedCounsel',
  emergency: 'escalation.typeEmergency',
};

export function EscalationScreen({ answer }: { answer: EscalationAnswer }) {
  const { t } = useTranslation();
  return (
    <section className={styles.screen} aria-label={t('escalation.referralSectionLabel')}>
      <div className={styles.strip}>
        <JurisdictionBadge jurisdiction={answer.jurisdiction} />
      </div>

      <h2 className={styles.headline}>{t('escalation.headline')}</h2>
      <p className={styles.message}>{answer.escalation.message}</p>

      <span className={styles.sectionLabel}>{t('escalation.whereToGetHelp')}</span>
      {answer.escalation.resources.map((resource) => (
        <article key={resource.name} className={styles.resource}>
          <span className={styles.typeTag} data-type={resource.type}>
            {t(TYPE_LABEL_KEY[resource.type])}
          </span>
          <p className={styles.name}>{resource.name}</p>
          {resource.contact && <p className={styles.contact}>{resource.contact}</p>}
          {resource.note && <p className={styles.note}>{resource.note}</p>}
        </article>
      ))}

      <p className={styles.footer}>{t('escalation.footer')}</p>
    </section>
  );
}
