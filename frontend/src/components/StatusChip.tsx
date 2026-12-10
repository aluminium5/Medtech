type Tone = 'neutral' | 'ok' | 'warn' | 'danger' | 'steel' | 'amber'

const toneMap: Record<Tone, string> = {
  neutral: 'bg-canvas-deep text-ink-soft border-line',
  ok: 'bg-ok-soft text-ok border-[#c5d9cb]',
  warn: 'bg-warn-soft text-warn border-[#e2d6a8]',
  danger: 'bg-danger-soft text-danger border-[#e0c4c4]',
  steel: 'bg-steel-soft text-steel border-[#c5d5dc]',
  amber: 'bg-amber-soft text-amber-ink border-[#e4c8c8]',
}

const markMap: Record<Tone, string> = {
  neutral: '■',
  ok: '▲',
  warn: '◆',
  danger: '✕',
  steel: '▸',
  amber: '★',
}

type Props = {
  label: string
  tone?: Tone
  className?: string
}

/** Square-edge status cue — color + glyph + text (never color alone). */
export function StatusChip({ label, tone = 'neutral', className = '' }: Props) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 border px-2 py-0.5 text-xs font-medium tracking-wide ${toneMap[tone]} ${className}`}
    >
      <span className="font-mono-data text-[10px] leading-none" aria-hidden>
        {markMap[tone]}
      </span>
      {label}
    </span>
  )
}
