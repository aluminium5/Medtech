import { CheckCircle2, Hospital, ListOrdered } from 'lucide-react'
import type { Pathway } from '../lib/api'
import { inr } from '../lib/api'
import { Button } from './Button'
import { StatusChip } from './StatusChip'

type Props = {
  pathway: Pathway
  recommended?: boolean
  onSelect?: () => void
  selected?: boolean
}

export function PathwayCard({ pathway, recommended, onSelect, selected }: Props) {
  const isA = pathway.pathway === 'A_OPTIMAL'
  const tone = pathway.blocked ? 'danger' : recommended ? 'ok' : 'steel'

  return (
    <article
      className={`flex h-full flex-col border bg-panel transition-colors ${
        selected ? 'border-steel ring-1 ring-steel' : 'border-line'
      } ${recommended ? 'shadow-[inset_3px_0_0_0_var(--color-amber)]' : ''}`}
    >
      <header className="flex items-start justify-between gap-3 border-b border-line px-4 py-3">
        <div>
          <div className="mb-1.5 flex flex-wrap items-center gap-2">
            <StatusChip label={isA ? 'Pathway A' : 'Pathway B'} tone={isA ? 'amber' : 'steel'} />
            {recommended && <StatusChip label="Recommended" tone="ok" />}
            {pathway.blocked && <StatusChip label="Blocked" tone="danger" />}
          </div>
          <h3 className="text-sm font-semibold text-ink">{pathway.title}</h3>
          <p className="mt-1 text-xs leading-relaxed text-mute">{pathway.summary}</p>
        </div>
      </header>

      <div className="grid grid-cols-2 gap-px border-b border-line bg-line sm:grid-cols-4">
        {[
          { k: 'Bill', v: pathway.total_bill_inr },
          { k: 'Govt', v: pathway.govt_payout_inr },
          { k: 'Private', v: pathway.private_payout_inr },
          { k: 'Your OOP', v: pathway.patient_oop_inr },
        ].map((cell) => (
          <div key={cell.k} className="bg-panel px-3 py-2.5">
            <p className="text-[10px] uppercase tracking-wider text-mute">{cell.k}</p>
            <p className={`font-mono-data text-sm font-medium ${cell.k === 'Your OOP' ? 'text-amber-ink' : 'text-ink'}`}>
              {inr(cell.v)}
            </p>
          </div>
        ))}
      </div>

      <div className="flex-1 space-y-4 p-4">
        <div>
          <p className="mb-2 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-mute">
            <ListOrdered size={12} aria-hidden /> Execution steps
          </p>
          <ol className="space-y-1.5">
            {pathway.steps.map((step, i) => (
              <li key={step} className="flex gap-2 text-xs text-ink-soft">
                <span className="font-mono-data mt-0.5 inline-flex h-4 w-4 shrink-0 items-center justify-center border border-line bg-canvas text-[10px]">
                  {i + 1}
                </span>
                <span>{step}</span>
              </li>
            ))}
          </ol>
        </div>

        {pathway.line_items.length > 0 && (
          <div>
            <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-mute">Ledger</p>
            <ul className="divide-y divide-line border border-line">
              {pathway.line_items.map((item) => (
                <li key={item.label + item.amount_inr} className="flex justify-between gap-3 px-2.5 py-1.5 text-xs">
                  <span className="text-ink-soft">{item.label}</span>
                  <span className={`font-mono-data shrink-0 ${item.amount_inr < 0 ? 'text-ok' : 'text-ink'}`}>
                    {inr(item.amount_inr)}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {pathway.hospitals.length > 0 && (
          <div>
            <p className="mb-2 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-mute">
              <Hospital size={12} aria-hidden /> Empanelled options
            </p>
            <ul className="space-y-1">
              {pathway.hospitals.slice(0, 3).map((h) => (
                <li
                  key={String(h.hospital_id)}
                  className="flex items-center justify-between gap-2 border border-line bg-canvas px-2.5 py-1.5 text-xs"
                >
                  <span className="font-medium text-ink">{String(h.hospital_name)}</span>
                  <span className="font-mono-data text-mute">
                    {String(h.district)} · {String(h.hospital_type)}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {pathway.warnings.length > 0 && (
          <ul className="space-y-1 border border-[#e2d6a8] bg-warn-soft px-3 py-2">
            {pathway.warnings.map((w) => (
              <li key={w} className="text-xs text-warn">
                {w}
              </li>
            ))}
          </ul>
        )}
      </div>

      {onSelect && (
        <div className="border-t border-line p-3">
          <Button
            variant={selected ? 'amber' : 'secondary'}
            className="w-full"
            disabled={pathway.blocked}
            onClick={onSelect}
            icon={selected ? <CheckCircle2 size={15} /> : undefined}
          >
            {pathway.blocked
              ? pathway.block_reason || 'Unavailable'
              : selected
                ? 'Selected pathway'
                : `Choose ${isA ? 'A' : 'B'}`}
          </Button>
        </div>
      )}

      <span className="sr-only">Status tone {tone}</span>
    </article>
  )
}
