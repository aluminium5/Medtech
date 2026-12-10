/** Light clinical graphic — cool grid + thin crimson cue, no gradients. */
export function GraphicRail({ className = '' }: { className?: string }) {
  return (
    <div
      className={`relative overflow-hidden border border-line bg-panel ${className}`}
      aria-hidden
    >
      <div className="absolute inset-0 surface-grid opacity-70" />
      <div className="absolute inset-0 surface-hatch" />
      <svg className="absolute inset-0 h-full w-full" viewBox="0 0 200 320" preserveAspectRatio="none">
        <line x1="0" y1="40" x2="200" y2="40" stroke="#d7dce0" strokeWidth="1" />
        <line x1="0" y1="160" x2="200" y2="160" stroke="#d7dce0" strokeWidth="1" />
        <line x1="0" y1="280" x2="200" y2="280" stroke="#d7dce0" strokeWidth="1" />
        <polyline
          points="20,280 60,200 100,220 140,100 180,140"
          fill="none"
          stroke="#1f3d4d"
          strokeWidth="1.5"
          strokeDasharray="120"
          className="animate-draw"
        />
        {/* Small red clinical accent bar — hint only */}
        <rect x="20" y="48" width="28" height="6" fill="#a84545" opacity="0.9" />
        <rect x="20" y="62" width="56" height="3" fill="#1f3d4d" opacity="0.35" />
        <rect x="20" y="70" width="44" height="3" fill="#1f3d4d" opacity="0.22" />
        {/* Pulse tick marks */}
        <polyline
          points="120,56 132,56 136,44 142,68 148,56 168,56"
          fill="none"
          stroke="#a84545"
          strokeWidth="1.25"
          opacity="0.55"
        />
      </svg>
    </div>
  )
}
