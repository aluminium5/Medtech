type Props = { className?: string; size?: number }

/** Clinical mark — slate cross-bar + restrained crimson frame. */
export function BrandMark({ className = '', size = 28 }: Props) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 32 32"
      fill="none"
      className={className}
      aria-hidden
    >
      <rect x="2" y="2" width="28" height="28" stroke="currentColor" className="text-amber" strokeWidth="2" />
      {/* Simplified caduceus-free clinical “VS” block */}
      <path
        d="M8 22 V10 H12 L16 18 L20 10 H24 V22 H21 V14 L17.5 20 H14.5 L11 14 V22 Z"
        className="fill-steel"
      />
      <line x1="8" y1="24.5" x2="24" y2="24.5" stroke="currentColor" className="text-amber" strokeWidth="1.25" opacity="0.85" />
    </svg>
  )
}
