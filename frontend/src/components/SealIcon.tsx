interface SealIconProps {
  size?: number;
  className?: string;
}

/** Verified-seal motif (teal stamp). Decorative by default — pairs with visible text. */
export function SealIcon({ size = 32, className }: SealIconProps) {
  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <circle cx="12" cy="12" r="10" />
      <circle cx="12" cy="12" r="7.2" strokeWidth="1" strokeDasharray="2.1 1.7" />
      <path d="M8.6 12.2l2.2 2.3 4.6-5" />
    </svg>
  );
}
