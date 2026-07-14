import { useState } from 'react';
import { API_BASE_URL } from '../../api/http';
import type { Source } from '../../types/answer';
import { SealIcon } from '../SealIcon';
import styles from './SourceCard.module.css';

/**
 * Expandable per the Phase 3 deliverable: collapsed shows a two-line quote
 * excerpt; expanding reveals the full passage plus a view-source link.
 * `source.url` is whatever the caller supplies — mock data uses a
 * placeholder `internal://` URL, the real backend supplies the real
 * India Code PDF URL from the retrieved chunk (or, for `user_document`
 * sources, a relative `/api/documents/{id}` path — prefixed with the API
 * base URL below, since it isn't a full URL the way official sources'
 * URLs are); this component doesn't need to know which official kind.
 *
 * secondary_commentary sources must be visibly secondary (schema doc):
 * they get no verified seal and carry an explicit tag instead.
 *
 * `user_document` (Feature #5) gets its own, even more explicit
 * treatment: a plain document icon — deliberately not a seal variant, not
 * even a hollow/dashed one — and "Your document — not verified law"
 * copy. A personal upload must never visually read as any tier of
 * verified or semi-verified official source.
 */
export function SourceCard({ source }: { source: Source }) {
  const [expanded, setExpanded] = useState(false);
  const detailId = `source-detail-${source.source_id}`;
  const secondary = source.kind === 'secondary_commentary';
  const userDocument = source.kind === 'user_document';
  const sourceUrl = userDocument ? `${API_BASE_URL}${source.url}` : source.url;

  return (
    <article className={styles.card} data-expanded={expanded}>
      {userDocument ? (
        <svg
          className={styles.docIcon}
          width="22"
          height="22"
          viewBox="0 0 22 22"
          fill="none"
          role="img"
          aria-label="Your own uploaded document — not verified law"
        >
          <path
            d="M6 3h7l4 4v12a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1Z"
            stroke="currentColor"
            strokeWidth="1.3"
            strokeLinejoin="round"
          />
          <path d="M13 3v4h4" stroke="currentColor" strokeWidth="1.3" strokeLinejoin="round" />
          <path
            d="M7.5 12h7M7.5 15h7"
            stroke="currentColor"
            strokeWidth="1.1"
            strokeLinecap="round"
          />
        </svg>
      ) : secondary ? (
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
        {userDocument && (
          <span className={styles.userDocumentTag}>Your document — not verified law</span>
        )}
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
            <a className={styles.viewSource} href={sourceUrl}>
              View source ↗
            </a>
            <span className={styles.kind}>{source.kind.replace(/_/g, ' ')}</span>
          </div>
        )}
      </div>
    </article>
  );
}
