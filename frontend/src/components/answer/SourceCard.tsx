import { useState } from 'react';
import type { Source } from '../../types/answer';
import { SealIcon } from '../SealIcon';
import styles from './SourceCard.module.css';

/**
 * Expandable per the Phase 3 deliverable: collapsed shows a two-line quote
 * excerpt; expanding reveals the full passage plus a view-source link.
 * `source.url` is whatever the caller supplies — mock data uses a
 * placeholder `internal://` URL, the real backend (Phase 9) supplies the
 * real India Code PDF URL from the retrieved chunk; this component
 * doesn't need to know which.
 *
 * secondary_commentary sources must be visibly secondary (schema doc):
 * they get no verified seal and carry an explicit tag instead.
 */
export function SourceCard({ source }: { source: Source }) {
  const [expanded, setExpanded] = useState(false);
  const detailId = `source-detail-${source.source_id}`;
  const secondary = source.kind === 'secondary_commentary';

  return (
    <article className={styles.card} data-expanded={expanded}>
      {secondary ? (
        <svg
          className={styles.hollowSeal}
          width="22"
          height="22"
          viewBox="0 0 22 22"
          fill="none"
          role="img"
          aria-label="Secondary source — not verified official text"
        >
          <circle cx="11" cy="11" r="9.5" stroke="currentColor" strokeWidth="1.4" />
          <circle
            cx="11"
            cy="11"
            r="6.5"
            stroke="currentColor"
            strokeWidth="0.8"
            strokeDasharray="1 2"
          />
        </svg>
      ) : (
        <SealIcon size={22} className={styles.seal} label="Verified official source" />
      )}
      <div className={styles.body}>
        {secondary && <span className={styles.secondaryTag}>Secondary — not official text</span>}
        <button
          type="button"
          className={styles.titleRow}
          aria-expanded={expanded}
          aria-controls={detailId}
          onClick={() => setExpanded((v) => !v)}
        >
          <span className={styles.title}>{source.title}</span>
          <svg
            className={styles.chevron}
            width="14"
            height="14"
            viewBox="0 0 14 14"
            fill="none"
            aria-hidden="true"
          >
            <path
              d="M3 5.5L7 9.5L11 5.5"
              stroke="currentColor"
              strokeWidth="1.6"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </button>
        <p className={styles.publisher}>{source.publisher}</p>
        <div className={styles.quote} data-clamped={!expanded}>
          <span className={styles.citationCode}>{source.source_id}</span>
          &ldquo;{source.quoted_passage}&rdquo;
        </div>
        {expanded && (
          <div className={styles.detail} id={detailId}>
            <a
              className={styles.viewSource}
              href={source.url}
              title="Resolves to the retrieved source text once the backend is connected (Phase 9)"
            >
              View source ↗
            </a>
            <span className={styles.kind}>{source.kind.replace(/_/g, ' ')}</span>
          </div>
        )}
      </div>
    </article>
  );
}
