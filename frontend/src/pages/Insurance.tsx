import { Plus, Trash2 } from 'lucide-react'
import { useEffect, useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { Button } from '../components/Button'
import { Panel } from '../components/Panel'
import { StatusChip } from '../components/StatusChip'
import { api, inr, readSessionLocal, type PrivatePolicy } from '../lib/api'

const blank: PrivatePolicy = {
  insurer_name: 'Star Health',
  product_name: 'Red Carpet',
  sum_insured_inr: 500000,
  senior_copay_pct: 30,
  room_rent_pct_si: 1,
  ped_waiting_months: 24,
  ped_months_elapsed: 12,
  is_super_topup: false,
  deductible_inr: 0,
}

export function Insurance() {
  const [{ sessionId }] = useState(() => readSessionLocal())
  const [policies, setPolicies] = useState<PrivatePolicy[]>([])
  const [cis, setCis] = useState<Record<string, unknown>[]>([])
  const [draft, setDraft] = useState<PrivatePolicy>(blank)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [msg, setMsg] = useState<string | null>(null)

  async function refresh(sid: string) {
    const [p, c] = await Promise.all([api.getPolicies(sid), api.cis()])
    setPolicies(p.items)
    setCis(c.items)
  }

  useEffect(() => {
    if (!sessionId) return
    refresh(sessionId).catch((e) => setError(e instanceof Error ? e.message : 'Load failed'))
  }, [sessionId])

  async function add() {
    if (!sessionId) return
    setBusy(true)
    setError(null)
    try {
      const res = await api.addPolicy(sessionId, draft)
      setPolicies(res.items)
      setMsg('Policy added — it will stack in Pathway A on Assess')
      setDraft({ ...blank })
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not add policy')
    } finally {
      setBusy(false)
    }
  }

  async function remove(index: number) {
    if (!sessionId) return
    setBusy(true)
    try {
      const res = await api.deletePolicy(sessionId, index)
      setPolicies(res.items)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Delete failed')
    } finally {
      setBusy(false)
    }
  }

  function applyCis(row: Record<string, unknown>) {
    setDraft({
      insurer_name: String(row.insurer_name || ''),
      product_name: String(row.product_name || ''),
      sum_insured_inr: Number(row.sum_insured_min_inr || 500000),
      senior_copay_pct: Number(row.senior_copay_pct || 0),
      room_rent_cap_inr: (row.room_rent_cap_inr as number | null) ?? null,
      room_rent_pct_si: (row.room_rent_pct_si as number | null) ?? null,
      ped_waiting_months: Number(row.ped_waiting_months || 0),
      ped_months_elapsed: 12,
      is_super_topup: Boolean(row.is_super_topup),
      deductible_inr: Number(row.deductible_inr || 0),
    })
    setMsg(`Loaded CIS defaults for ${row.product_name}`)
  }

  if (!sessionId) {
    return (
      <div className="animate-in mx-auto max-w-lg space-y-4 py-8 text-center">
        <h1 className="text-xl font-semibold text-ink">Private insurance</h1>
        <p className="text-sm text-mute">
          Complete the eligibility walkthrough first so policies attach to your session.
        </p>
        <Link to="/get-started">
          <Button variant="primary">Start walkthrough</Button>
        </Link>
      </div>
    )
  }

  return (
    <div className="animate-in space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-ink">Private insurance</h1>
        <p className="mt-1 text-sm text-mute">
          Street-smart hybrid cover — government first, private second for upgrades and gaps.
        </p>
      </div>

      {error && <div className="border border-[#e0c4c4] bg-danger-soft px-3 py-2 text-sm text-danger">{error}</div>}
      {msg && <div className="border border-[#c5d9cb] bg-ok-soft px-3 py-2 text-sm text-ok">{msg}</div>}

      <div className="grid gap-4 lg:grid-cols-2">
        <Panel title="Your policies" subtitle="Used automatically in Pathway A">
          {policies.length === 0 ? (
            <p className="py-6 text-center text-sm text-mute">No policies yet — add one or pick from CIS catalog.</p>
          ) : (
            <ul className="space-y-2">
              {policies.map((p, i) => (
                <li key={`${p.product_name}-${i}`} className="flex items-start justify-between gap-2 border border-line bg-canvas p-3">
                  <div>
                    <p className="text-sm font-semibold text-ink">{p.product_name}</p>
                    <p className="text-xs text-mute">{p.insurer_name}</p>
                    <p className="mt-1 font-mono-data text-xs text-ink-soft">
                      SI {inr(p.sum_insured_inr)} · co-pay {p.senior_copay_pct ?? 0}% · PED {p.ped_waiting_months ?? 0} mo
                    </p>
                    <div className="mt-1 flex flex-wrap gap-1">
                      {p.is_super_topup ? <StatusChip label="Super Top-Up" tone="amber" /> : null}
                      {p.is_corporate_retiree ? <StatusChip label="Corporate retiree" tone="steel" /> : null}
                    </div>
                  </div>
                  <Button variant="ghost" disabled={busy} onClick={() => void remove(i)} icon={<Trash2 size={14} />}>
                    Remove
                  </Button>
                </li>
              ))}
            </ul>
          )}
          <div className="mt-3">
            <Link to="/assess">
              <Button variant="amber" className="w-full">
                Optimize with these policies
              </Button>
            </Link>
          </div>
        </Panel>

        <Panel title="Add policy" subtitle="Or fill from IRDAI CIS defaults">
          <div className="grid gap-2 sm:grid-cols-2">
            <Field label="Insurer">
              <input className="field" value={draft.insurer_name} onChange={(e) => setDraft({ ...draft, insurer_name: e.target.value })} />
            </Field>
            <Field label="Product">
              <input className="field" value={draft.product_name} onChange={(e) => setDraft({ ...draft, product_name: e.target.value })} />
            </Field>
            <Field label="Sum insured (₹)">
              <input
                type="number"
                className="field font-mono-data"
                value={draft.sum_insured_inr}
                onChange={(e) => setDraft({ ...draft, sum_insured_inr: Number(e.target.value) })}
              />
            </Field>
            <Field label="Senior co-pay %">
              <input
                type="number"
                className="field font-mono-data"
                value={draft.senior_copay_pct ?? 0}
                onChange={(e) => setDraft({ ...draft, senior_copay_pct: Number(e.target.value) })}
              />
            </Field>
            <Field label="PED waiting (months)">
              <input
                type="number"
                className="field font-mono-data"
                value={draft.ped_waiting_months ?? 0}
                onChange={(e) => setDraft({ ...draft, ped_waiting_months: Number(e.target.value) })}
              />
            </Field>
            <Field label="PED elapsed (months)">
              <input
                type="number"
                className="field font-mono-data"
                value={draft.ped_months_elapsed ?? 0}
                onChange={(e) => setDraft({ ...draft, ped_months_elapsed: Number(e.target.value) })}
              />
            </Field>
          </div>
          <div className="mt-3 flex flex-wrap gap-3 text-xs">
            <label className="flex items-center gap-1.5">
              <input
                type="checkbox"
                checked={!!draft.is_super_topup}
                onChange={(e) => setDraft({ ...draft, is_super_topup: e.target.checked })}
                className="accent-steel"
              />
              Super Top-Up
            </label>
            <label className="flex items-center gap-1.5">
              <input
                type="checkbox"
                checked={!!draft.is_corporate_retiree}
                onChange={(e) => setDraft({ ...draft, is_corporate_retiree: e.target.checked, zero_copay: e.target.checked })}
                className="accent-steel"
              />
              Corporate retiree (0% co-pay)
            </label>
          </div>
          {draft.is_super_topup && (
            <label className="mt-2 block">
              <span className="mb-1 block text-[11px] font-semibold uppercase tracking-wider text-mute">Deductible (₹)</span>
              <input
                type="number"
                className="field font-mono-data"
                value={draft.deductible_inr ?? 0}
                onChange={(e) => setDraft({ ...draft, deductible_inr: Number(e.target.value) })}
              />
            </label>
          )}
          <Button className="mt-4 w-full" variant="primary" disabled={busy} onClick={() => void add()} icon={<Plus size={15} />}>
            Save to session
          </Button>
        </Panel>
      </div>

      <Panel title="CIS catalog" subtitle="Tap a product to pre-fill co-pay / PED from scraped sheets">
        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
          {cis.map((row) => (
            <button
              key={`${row.insurer_name}-${row.product_name}`}
              type="button"
              onClick={() => applyCis(row)}
              className="border border-line bg-canvas p-3 text-left hover:border-steel hover:bg-steel-soft/40"
            >
              <p className="text-sm font-medium text-ink">{String(row.product_name)}</p>
              <p className="text-xs text-mute">{String(row.insurer_name)}</p>
              <p className="mt-2 font-mono-data text-[11px] text-ink-soft">
                Co-pay {String(row.senior_copay_pct)}% · PED {String(row.ped_waiting_months)} mo
              </p>
            </button>
          ))}
          {cis.length === 0 && <p className="text-sm text-mute">No CIS data — run Pipeline scrape.</p>}
        </div>
      </Panel>
    </div>
  )
}

function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <label className="block">
      <span className="mb-1 block text-[11px] font-semibold uppercase tracking-wider text-mute">{label}</span>
      {children}
    </label>
  )
}
