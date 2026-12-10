import { INDIA_STATES } from '../lib/states'

type Props = {
  value: string
  onChange: (code: string) => void
  /** Include "ALL INDIA" option for directory filters */
  allowAll?: boolean
  id?: string
  className?: string
  disabled?: boolean
}

export function StateSelect({
  value,
  onChange,
  allowAll = false,
  id,
  className = '',
  disabled,
}: Props) {
  const selectedName =
    value === 'ALL'
      ? 'All India'
      : INDIA_STATES.find((s) => s.code === value)?.name ?? value

  return (
    <div className={className}>
      <select
        id={id}
        disabled={disabled}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="field"
        aria-label="State or Union Territory"
      >
        {allowAll && <option value="ALL">All India — every State & UT</option>}
        {INDIA_STATES.map((s) => (
          <option key={s.code} value={s.code}>
            {s.code} — {s.name}
          </option>
        ))}
      </select>
      <p className="mt-1 text-[11px] text-mute">{selectedName}</p>
    </div>
  )
}
