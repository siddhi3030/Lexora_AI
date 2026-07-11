interface SealIconProps {
  size?: number;
  className?: string;
  /** Accessible name. Omit for decorative use (renders aria-hidden). */
  label?: string;
}

/**
 * Verified-seal motif, matching the mockup's source-card seal exactly:
 * 22px viewBox, seal-green strokes, outer ring r9.5 @ 1.4, inner dashed
 * ring r6.5 @ 0.8 with dasharray 1 2, check @ 1.6.
 */
export function SealIcon({ size = 22, className, label }: SealIconProps) {
  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 22 22"
      fill="none"
      role={label ? 'img' : undefined}
      aria-label={label}
      aria-hidden={label ? undefined : true}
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
      <path
        d="M7.8 11.2L9.8 13.2L14.2 8.2"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
