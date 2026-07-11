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
 */

const TYPE_LABEL: Record<EscalationResource['type'], string> = {
  legal_aid: 'Free legal aid',
  licensed_counsel_referral: 'Licensed advocate',
  emergency: 'Emergency',
};

export function EscalationScreen({ answer }: { answer: EscalationAnswer }) {
  return (
    <section className={styles.screen} aria-label="Referral to legal help">
      <div className={styles.strip}>
        <JurisdictionBadge jurisdiction={answer.jurisdiction} />
      </div>

      <h2 className={styles.headline}>This one needs a licensed advocate.</h2>
      <p className={styles.message}>{answer.escalation.message}</p>

      <span className={styles.sectionLabel}>Where to get help</span>
      {answer.escalation.resources.map((resource) => (
        <article key={resource.name} className={styles.resource}>
          <span className={styles.typeTag} data-type={resource.type}>
            {TYPE_LABEL[resource.type]}
          </span>
          <p className={styles.name}>{resource.name}</p>
          {resource.contact && <p className={styles.contact}>{resource.contact}</p>}
          {resource.note && <p className={styles.note}>{resource.note}</p>}
        </article>
      ))}

      <p className={styles.footer}>
        General legal information, not legal advice — and on questions like this one, Lexora stops
        before the advice line on purpose. The people above are licensed to go further, and starting
        with the free channels costs you nothing.
      </p>
    </section>
  );
}
