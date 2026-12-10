import { Calculator, RotateCcw } from 'lucide-react'
import { useEffect, useState, type ReactNode } from 'react'
import { Button } from '../components/Button'
import { Panel } from '../components/Panel'
import { PathwayCard } from '../components/PathwayCard'
import { StatusChip } from '../components/StatusChip'
import { StateSelect } from '../components/StateSelect'
import { api, type OptimizeResult, type PrivatePolicy } from '../lib/api'
const RATIONS = ['AAY', 'PHH', 'YELLOW', 'ORANGE', 'WHITE', 'NONE', 'UNKNOWN']
const EXCLUSIONS = ['NONE', 'CGHS', 'ECHS', 'CAPF']

const emptyPolicy: PrivatePolicy = {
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

export function Assess() {
  const [age, setAge] = useState(72)
  const [state, setState] = useState('MH')
  const [ration, setRation] = useState('ORANGE')
  const [exclusion, setExclusion] = useState('NONE')
  const [ailment, setAilment] = useState('total knee replacement')
  const [bill, setBill] = useState(250000)
  const [room, setRoom] = useState(5000)
  const [empanelled, setEmpanelled] = useState(true)
  const [usePolicy, setUsePolicy] = useState(true)
  const [policy, setPolicy] = useState<PrivatePolicy>(emptyPolicy)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<OptimizeResult | null>(null)
  const [selected, setSelected] = useState<string | null>(null)
  const [sessionId, setSessionId] = useState<string | null>(null)

  useEffect(() => {
    const sid = sessionStorage.getItem('vs_session')
    const raw = sessionStorage.getItem('vs_profile')
    if (sid) setSessionId(sid)
    if (raw) {
      try {
        const p = JSON.parse(raw) as Record<string, unknown>
        if (typeof p.age_years === 'number') setAge(p.age_years)
        if (typeof p.state_code === 'string') setState(p.state_code)
        if (typeof p.ration_category === 'string') setRation(p.ration_category)
        if (typeof p.exclusion_type === 'string') setExclusion(p.exclusion_type)
      } catch {
        /* ignore */
      }
    }
  }, [])

  async function run() {
    setBusy(true)
    setError(null)
    try {
      const data = await api.optimize({
        age_years: age,
        state_code: state,
        ration_category: ration,
        exclusion_type: exclusion,
        ailment_query: ailment,
        estimated_bill_inr: bill,
        room_rent_per_day: room,
        hospital_empanelled: empanelled,
        private_policies: usePolicy ? [policy] : [],
        session_id: sessionId,
      })
      setResult(data)
      setSelected(data.recommended)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Optimize failed')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="animate-in space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-ink">Assess</h1>
          <p className="mt-1 text-sm text-mute">
            Pan-India rules engine — Pathway A & B financial/clinical calculator.
          </p>
        </div>
        {sessionId && <StatusChip label={`Session ${sessionId.slice(0, 8)}`} tone="steel" />}
      </div>

      <div className="grid gap-4 lg:grid-cols-[0.95fr_1.05fr]">
        <Panel title="Eligibility & procedure" subtitle="All money math is deterministic code">
          <div className="space-y-4">
            <Field label="Age (years)">
              <input
                type="number"
                min={60}
                max={120}
                value={age}
                onChange={(e) => setAge(Number(e.target.value))}
                className="field"
              />
            </Field>

            <div className="grid grid-cols-2 gap-3">
              <Field label="State">
                <StateSelect value={state} onChange={setState} />
              </Field>
              <Field label="Central exclusion">
                <div className="flex flex-wrap gap-1">
                  {EXCLUSIONS.map((x) => (
                    <Toggle
                      key={x}
                      active={exclusion === x}
                      onClick={() => setExclusion(x)}
                      label={x}
                      danger={x !== 'NONE'}
                    />
                  ))}
                </div>
              </Field>
            </div>

            <Field label="Ration card category">
              <div className="flex flex-wrap gap-1">
                {RATIONS.map((r) => (
                  <Toggle key={r} active={ration === r} onClick={() => setRation(r)} label={r} />
                ))}
              </div>
            </Field>

            <Field label="Ailment / procedure">
              <input
                value={ailment}
                onChange={(e) => setAilment(e.target.value)}
                className="field"
                placeholder="e.g. CABG, cataract, dialysis"
              />
            </Field>

            <div className="grid grid-cols-2 gap-3">
              <Field label="Estimated bill (₹)">
                <input
                  type="number"
                  value={bill}
                  onChange={(e) => setBill(Number(e.target.value))}
                  className="field font-mono-data"
                />
              </Field>
              <Field label="Room rent / day (₹)">
                <input
                  type="number"
                  value={room}
                  onChange={(e) => setRoom(Number(e.target.value))}
                  className="field font-mono-data"
                />
              </Field>
            </div>

            <label className="flex items-center gap-2 text-xs text-ink-soft">
              <input
                type="checkbox"
                checked={empanelled}
                onChange={(e) => setEmpanelled(e.target.checked)}
                className="accent-steel"
              />
              Hospital is PM-JAY / state-scheme empanelled
            </label>

            <div className="border border-line">
              <button
                type="button"
                className="flex w-full items-center justify-between bg-canvas px-3 py-2 text-left text-xs font-semibold text-ink"
                onClick={() => setUsePolicy((v) => !v)}
              >
                Private policy CIS parameters
                <StatusChip label={usePolicy ? 'Included' : 'Off'} tone={usePolicy ? 'amber' : 'neutral'} />
              </button>
              {usePolicy && (
                <div className="grid gap-2 border-t border-line p-3 sm:grid-cols-2">
                  <Field label="Insurer">
                    <input
                      className="field"
                      value={policy.insurer_name}
                      onChange={(e) => setPolicy({ ...policy, insurer_name: e.target.value })}
                    />
                  </Field>
                  <Field label="Product">
                    <input
                      className="field"
                      value={policy.product_name}
                      onChange={(e) => setPolicy({ ...policy, product_name: e.target.value })}
                    />
                  </Field>
                  <Field label="Sum insured">
                    <input
                      type="number"
                      className="field font-mono-data"
                      value={policy.sum_insured_inr}
                      onChange={(e) => setPolicy({ ...policy, sum_insured_inr: Number(e.target.value) })}
                    />
                  </Field>
                  <Field label="Senior co-pay %">
                    <input
                      type="number"
                      className="field font-mono-data"
                      value={policy.senior_copay_pct ?? 0}
                      onChange={(e) => setPolicy({ ...policy, senior_copay_pct: Number(e.target.value) })}
                    />
                  </Field>
                  <Field label="PED wait (months)">
                    <input
                      type="number"
                      className="field font-mono-data"
                      value={policy.ped_waiting_months ?? 0}
                      onChange={(e) => setPolicy({ ...policy, ped_waiting_months: Number(e.target.value) })}
                    />
                  </Field>
                  <Field label="PED elapsed (months)">
                    <input
                      type="number"
                      className="field font-mono-data"
                      value={policy.ped_months_elapsed ?? 0}
                      onChange={(e) => setPolicy({ ...policy, ped_months_elapsed: Number(e.target.value) })}
                    />
                  </Field>
                </div>
              )}
            </div>

            <div className="flex flex-wrap gap-2">
              <Button variant="primary" disabled={busy || !ailment} onClick={run} icon={<Calculator size={15} />}>
                {busy ? 'Calculating…' : 'Compute pathways'}
              </Button>
              <Button
                variant="ghost"
                onClick={() => {
                  setResult(null)
                  setSelected(null)
                  setError(null)
                }}
                icon={<RotateCcw size={15} />}
              >
                Clear result
              </Button>
            </div>
          </div>
        </Panel>

        <div className="space-y-4">
          {error && (
            <div className="border border-[#e0c4c4] bg-danger-soft px-3 py-2 text-sm text-danger" role="alert">
              {error}
            </div>
          )}

          {!result && !error && (
            <div className="flex h-full min-h-64 flex-col items-center justify-center border border-dashed border-line-strong bg-panel surface-hatch px-6 text-center">
              <p className="text-sm font-medium text-ink">No run yet</p>
              <p className="mt-1 max-w-xs text-xs text-mute">
                Submit eligibility + ailment to generate Pathway A (optimal) and Pathway B (govt fallback).
              </p>
            </div>
          )}

          {result && (
            <div className="animate-in-delay space-y-4">
              {result.veto_messages.length > 0 && (
                <div className="border border-[#e0c4c4] bg-danger-soft px-3 py-3" role="alert">
                  <p className="text-xs font-semibold uppercase tracking-wider text-danger">Hard veto</p>
                  {result.veto_messages.map((m) => (
                    <p key={m} className="mt-1 text-xs leading-relaxed text-danger">
                      {m}
                    </p>
                  ))}
                </div>
              )}

              <div className="border border-line bg-panel px-3 py-2 text-xs text-ink-soft">
                <span className="font-medium text-ink">Matched package: </span>
                <span className="font-mono-data">
                  {result.matched_package
                    ? `${String(result.matched_package.package_code)} — ${String(result.matched_package.package_name)}`
                    : 'None'}
                </span>
              </div>

              <div className="grid gap-3 xl:grid-cols-2">
                <PathwayCard
                  pathway={result.pathway_a}
                  recommended={result.recommended === 'A_OPTIMAL'}
                  selected={selected === 'A_OPTIMAL'}
                  onSelect={() => setSelected('A_OPTIMAL')}
                />
                <PathwayCard
                  pathway={result.pathway_b}
                  recommended={result.recommended === 'B_GOVT_FALLBACK'}
                  selected={selected === 'B_GOVT_FALLBACK'}
                  onSelect={() => setSelected('B_GOVT_FALLBACK')}
                />
              </div>
            </div>
          )}
        </div>
      </div>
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

function Toggle({
  active,
  onClick,
  label,
  mono,
  danger,
}: {
  active: boolean
  onClick: () => void
  label: string
  mono?: boolean
  danger?: boolean
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`border px-2 py-1 text-[11px] font-medium transition-colors ${mono ? 'font-mono-data' : ''} ${
        active
          ? danger
            ? 'border-danger bg-danger text-white'
            : 'border-steel bg-steel text-white'
          : 'border-line bg-panel text-ink-soft hover:border-steel'
      }`}
    >
      {label}
    </button>
  )
}
