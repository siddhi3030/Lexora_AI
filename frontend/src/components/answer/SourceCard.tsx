import type { AnswerSource } from '../../types/answer';
import { SealIcon } from '../SealIcon';
import styles from './SourceCard.module.css';

export function SourceCard({ source }: { source: AnswerSource }) {
  return (
    <article className={styles.card}>
      <div className={styles.header}>
        <SealIcon size={18} className={styles.seal} />
        <h4 className={styles.title}>{source.title}</h4>
        <span className={styles.code}>
          {source.source_id} · {source.kind.replace(/_/g, ' ')}
        </span>
      </div>
      <p className={styles.publisher}>{source.publisher}</p>
      <blockquote className={styles.quote}>“{source.quoted_passage}”</blockquote>
    </article>
  );
}
