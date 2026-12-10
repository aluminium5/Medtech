import { Search } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Button } from '../components/Button'
import { Panel } from '../components/Panel'
import { StatusChip } from '../components/StatusChip'
import { StateSelect } from '../components/StateSelect'
import { api } from '../lib/api'

export function Hospitals() {
  const [state, setState] = useState('ALL')
  const [specialty, setSpecialty] = useState('')
  const [q, setQ] = useState('')
  const [hospitalType, setHospitalType] = useState('')
  const [nabhOnly, setNabhOnly] = useState(false)
  const [items, setItems] = useState<Record<string, unknown>[]>([])
  const [total, setTotal] = useState(0)
  const [note, setNote] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function load() {
    setBusy(true)
    setError(null)
    try {
      const res = await api.hospitals(state, specialty || undefined, {
        q: q || undefined,
        hospital_type: hospitalType || undefined,
        nabh_only: nabhOnly || undefined,
        limit: 1000,
      })
      setItems(res.items)
      setTotal(res.count)
      setNote(res.note ?? null)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load hospitals')
    } finally {
      setBusy(false)
    }
  }

  useEffect(() => {
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return (
    <div className="animate-in space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-ink">Empanelled hospitals — All India</h1>
        <p className="mt-1 text-sm text-mute">
          Pan-India PM-JAY / state-scheme directory for pathway routing.
        </p>
      </div>

      <Panel title="Filters" subtitle={`${total} hospitals match`}>
        <div className="space-y-3">
          <div>
            <p className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-mute">State / UT</p>
            <StateSelect value={state} onChange={setState} allowAll />
          </div>

          <div className="flex flex-wrap items-end gap-3">
            <label className="min-w-[180px] flex-1">
              <span className="mb-1 block text-[11px] font-semibold uppercase tracking-wider text-mute">Search</span>
              <input
                className="field"
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder="Hospital, district, state code…"
              />
            </label>
            <label className="min-w-[160px] flex-1">
              <span className="mb-1 block text-[11px] font-semibold uppercase tracking-wider text-mute">Specialty</span>
              <input
                className="field"
                value={specialty}
                onChange={(e) => setSpecialty(e.target.value)}
                placeholder="Cardiology, Orthopaedics…"
              />
            </label>
            <div>
              <p className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-mute">Type</p>
              <div className="flex gap-1">
                {[
                  ['', 'Any'],
                  ['PUBLIC', 'Public'],
                  ['PRIVATE', 'Private'],
                ].map(([id, label]) => (
                  <button
                    key={id || 'any'}
                    type="button"
                    onClick={() => setHospitalType(id)}
                    className={`border px-2.5 py-1.5 text-xs ${
                      hospitalType === id ? 'border-steel bg-steel text-white' : 'border-line bg-panel'
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>
            </div>
            <label className="flex items-center gap-2 pb-2 text-xs text-ink-soft">
              <input
                type="checkbox"
                checked={nabhOnly}
                onChange={(e) => setNabhOnly(e.target.checked)}
                className="accent-steel"
              />
              NABH only
            </label>
            <Button variant="primary" disabled={busy} onClick={() => void load()} icon={<Search size={14} />}>
              {busy ? 'Loading…' : 'Apply'}
            </Button>
          </div>
        </div>
      </Panel>

      {note && <p className="text-[11px] text-mute">{note}</p>}
      {error && (
        <div className="border border-[#e0c4c4] bg-danger-soft px-3 py-2 text-sm text-danger">{error}</div>
      )}

      <div className="grid gap-2 sm:grid-cols-2">
        {items.map((h) => (
          <article key={`${h.state_code}-${h.hospital_id}`} className="border border-line bg-panel p-4">
            <div className="flex items-start justify-between gap-2">
              <div>
                <p className="font-mono-data text-[10px] text-mute">
                  {String(h.hospital_id)} · {String(h.state_code)}
                </p>
                <h2 className="text-sm font-semibold text-ink">{String(h.hospital_name)}</h2>
                <p className="mt-0.5 text-xs text-mute">
                  {String(h.district)}, {String(h.state_code)}
                  {h.pincode ? ` · ${h.pincode}` : ''}
                </p>
              </div>
              <div className="flex flex-col items-end gap-1">
                <StatusChip
                  label={String(h.hospital_type)}
                  tone={h.hospital_type === 'PUBLIC' ? 'steel' : 'neutral'}
                />
                {h.nabh_accredited ? <StatusChip label="NABH" tone="ok" /> : null}
              </div>
            </div>
            <div className="mt-3 flex flex-wrap gap-1">
              {(h.active_specialties as string[] | undefined)?.map((s) => (
                <button
                  key={s}
                  type="button"
                  onClick={() => setSpecialty(s)}
                  className="border border-line bg-canvas px-2 py-1 text-[11px] text-ink-soft hover:border-steel hover:text-steel"
                >
                  {s}
                </button>
              ))}
            </div>
            <div className="mt-3 flex flex-wrap gap-1">
              {(h.schemes as string[] | undefined)?.map((s) => (
                <StatusChip key={s} label={s} tone="amber" />
              ))}
            </div>
          </article>
        ))}
      </div>

      {items.length === 0 && !busy && (
        <div className="border border-dashed border-line-strong bg-panel py-12 text-center text-sm text-mute">
          No hospitals for this filter. Use Data → Seed all states.
        </div>
      )}
    </div>
  )
}
