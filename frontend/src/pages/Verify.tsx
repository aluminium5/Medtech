import { ArrowLeft, ArrowRight, CheckCircle2, FileUp } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Button } from '../components/Button'
import { Panel } from '../components/Panel'
import { StatusChip } from '../components/StatusChip'
import { StateSelect } from '../components/StateSelect'
import { api, saveSessionLocal } from '../lib/api'
const RATIONS = [
  { id: 'AAY', label: 'AAY (Antyodaya)' },
  { id: 'PHH', label: 'PHH (Priority)' },
  { id: 'YELLOW', label: 'Yellow (MH)' },
  { id: 'ORANGE', label: 'Orange (MH)' },
  { id: 'WHITE', label: 'White (MH)' },
  { id: 'NONE', label: 'No ration card' },
  { id: 'UNKNOWN', label: 'Not sure' },
]
const EXCLUSIONS = [
  { id: 'NONE', label: 'None of these' },
  { id: 'CGHS', label: 'CGHS' },
  { id: 'ECHS', label: 'ECHS' },
  { id: 'CAPF', label: 'CAPF' },
]

const STEPS = ['About you', 'Ration & schemes', 'Documents (optional)', 'Confirm']

export function Verify() {
  const navigate = useNavigate()
  const [step, setStep] = useState(0)
  const [age, setAge] = useState(68)
  const [state, setState] = useState('MH')
  const [district, setDistrict] = useState('')
  const [gender, setGender] = useState('O')
  const [ration, setRation] = useState('ORANGE')
  const [exclusion, setExclusion] = useState('NONE')
  const [hasPmjay, setHasPmjay] = useState(false)
  const [hasAbha, setHasAbha] = useState(false)
  const [secc, setSecc] = useState(false)
  const [welfare, setWelfare] = useState<string[]>([])
  const [extractions, setExtractions] = useState<Record<string, unknown>[]>([])
  const [docType, setDocType] = useState('RATION_CARD')
  const [ocrReady, setOcrReady] = useState<boolean | null>(null)
  const [ocrDetail, setOcrDetail] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api
      .ocrStatus()
      .then((s) => {
        setOcrReady(s.available)
        setOcrDetail(s.detail || '')
      })
      .catch(() => {
        setOcrReady(false)
        setOcrDetail('OCR status unreachable')
      })
  }, [])
  const [done, setDone] = useState<{
    session_id: string
    eligibility: Record<string, unknown>
    next_steps: string[]
  } | null>(null)

  function toggleWelfare(flag: string) {
    setWelfare((prev) => (prev.includes(flag) ? prev.filter((f) => f !== flag) : [...prev, flag]))
  }

  async function onFile(file: File | null) {
    if (!file) return
    setBusy(true)
    setError(null)
    try {
      const buf = await file.arrayBuffer()
      const bytes = new Uint8Array(buf)
      let binary = ''
      bytes.forEach((b) => {
        binary += String.fromCharCode(b)
      })
      const extracted = await api.ocr({
        document_type: docType,
        file_base64: btoa(binary),
        filename: file.name,
        mime_type: file.type || 'application/octet-stream',
      })
      setExtractions((prev) => [...prev, extracted])
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Upload parse failed')
    } finally {
      setBusy(false)
    }
  }

  async function submit() {
    setBusy(true)
    setError(null)
    try {
      const res = await api.walkthrough({
        age_years: age,
        state_code: state,
        district,
        gender,
        ration_category: ration,
        exclusion_type: exclusion,
        has_pmjay: hasPmjay,
        has_abha: hasAbha,
        secc_eligible: secc,
        welfare_flags: welfare,
        document_extractions: extractions,
      })
      saveSessionLocal(res.session_id, res.profile)
      setDone({
        session_id: res.session_id,
        eligibility: res.eligibility,
        next_steps: res.next_steps,
      })
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Walkthrough failed')
    } finally {
      setBusy(false)
    }
  }

  if (done) {
    const elig = done.eligibility
    return (
      <div className="animate-in mx-auto max-w-2xl space-y-5">
        <Panel title="You're set" subtitle="Eligibility snapshot from your answers">
          <div className="mb-4 flex items-center gap-2 text-ok">
            <CheckCircle2 size={20} aria-hidden />
            <span className="text-sm font-semibold">Session created · no DigiLocker required</span>
          </div>
          <dl className="grid gap-2 sm:grid-cols-2">
            {[
              ['PM-JAY eligible', elig.eligible_pmjay ? 'Yes' : 'Not from these answers'],
              ['State scheme', elig.eligible_state_scheme ? String(elig.state_scheme_code) : '—'],
              ['Ayushman Vay Vandana', elig.eligible_vay_vandana ? 'Age path open' : 'Not auto-applied'],
              ['Central scheme protect', elig.protect_central_scheme ? String(elig.exclusion_type) : 'No'],
            ].map(([k, v]) => (
              <div key={k} className="border border-line bg-canvas px-3 py-2">
                <dt className="text-[10px] uppercase tracking-wider text-mute">{k}</dt>
                <dd className="mt-0.5 text-sm font-medium text-ink">{v}</dd>
              </div>
            ))}
          </dl>
          {Array.isArray(elig.veto_messages) && (elig.veto_messages as string[]).length > 0 && (
            <div className="mt-3 border border-[#e0c4c4] bg-danger-soft px-3 py-2 text-xs text-danger">
              {(elig.veto_messages as string[]).map((m) => (
                <p key={m}>{m}</p>
              ))}
            </div>
          )}
          <ul className="mt-4 space-y-1 text-xs text-ink-soft">
            {done.next_steps.map((s) => (
              <li key={s}>▸ {s}</li>
            ))}
          </ul>
          <div className="mt-5 flex flex-wrap gap-2">
            <Button variant="primary" onClick={() => navigate('/app')}>
              Open dashboard
            </Button>
            <Button variant="secondary" onClick={() => navigate('/insurance')}>
              Add private insurance
            </Button>
            <Button variant="amber" onClick={() => navigate('/assess')}>
              Run pathway assess
            </Button>
          </div>
        </Panel>
      </div>
    )
  }

  return (
    <div className="animate-in mx-auto max-w-2xl space-y-5">
      <div>
        <Link to="/" className="text-xs text-mute hover:text-steel">
          ← Back to home
        </Link>
        <h1 className="mt-2 text-xl font-semibold text-ink">Eligibility walkthrough</h1>
        <p className="mt-1 text-sm text-mute">
          Same fields a hospital desk uses for PM-JAY / state scheme checks — no OTP login.
        </p>
      </div>

      <div className="flex gap-1">
        {STEPS.map((label, i) => (
          <button
            key={label}
            type="button"
            onClick={() => i < step && setStep(i)}
            className={`flex-1 border px-2 py-2 text-center text-[11px] font-medium ${
              i === step
                ? 'border-steel bg-steel text-white'
                : i < step
                  ? 'border-line bg-steel-soft text-steel'
                  : 'border-line bg-panel text-mute'
            }`}
          >
            {i + 1}. {label}
          </button>
        ))}
      </div>

      {error && (
        <div className="border border-[#e0c4c4] bg-danger-soft px-3 py-2 text-sm text-danger" role="alert">
          {error}
        </div>
      )}

      {step === 0 && (
        <Panel title="About you" subtitle="Age 60+ · state of residence">
          <div className="space-y-4">
            <label className="block">
              <span className="mb-1 block text-[11px] font-semibold uppercase tracking-wider text-mute">Age</span>
              <input
                type="number"
                min={60}
                max={120}
                value={age}
                onChange={(e) => setAge(Number(e.target.value))}
                className="field max-w-[8rem]"
              />
            </label>
            <div>
              <p className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-mute">State</p>
              <StateSelect value={state} onChange={setState} />
            </div>
            <label className="block">
              <span className="mb-1 block text-[11px] font-semibold uppercase tracking-wider text-mute">
                District (optional)
              </span>
              <input
                value={district}
                onChange={(e) => setDistrict(e.target.value)}
                className="field"
                placeholder="e.g. Pune"
              />
            </label>
            <div>
              <p className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-mute">Gender</p>
              <div className="flex gap-1">
                {[
                  ['M', 'Male'],
                  ['F', 'Female'],
                  ['O', 'Other / prefer not'],
                ].map(([id, label]) => (
                  <button
                    key={id}
                    type="button"
                    onClick={() => setGender(id)}
                    className={`border px-2.5 py-1.5 text-xs ${
                      gender === id ? 'border-steel bg-steel text-white' : 'border-line bg-panel'
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </Panel>
      )}

      {step === 1 && (
        <Panel title="Ration & existing cover" subtitle="Drives PM-JAY / MJPJAY / Vay Vandana rules">
          <div className="space-y-4">
            <div>
              <p className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-mute">Ration card</p>
              <div className="flex flex-wrap gap-1">
                {RATIONS.map((r) => (
                  <button
                    key={r.id}
                    type="button"
                    onClick={() => setRation(r.id)}
                    className={`border px-2.5 py-1.5 text-xs ${
                      ration === r.id ? 'border-steel bg-steel text-white' : 'border-line bg-panel'
                    }`}
                  >
                    {r.label}
                  </button>
                ))}
              </div>
            </div>
            <div>
              <p className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-mute">
                Central government health cover
              </p>
              <div className="flex flex-wrap gap-1">
                {EXCLUSIONS.map((x) => (
                  <button
                    key={x.id}
                    type="button"
                    onClick={() => setExclusion(x.id)}
                    className={`border px-2.5 py-1.5 text-xs ${
                      exclusion === x.id
                        ? x.id === 'NONE'
                          ? 'border-steel bg-steel text-white'
                          : 'border-danger bg-danger text-white'
                        : 'border-line bg-panel'
                    }`}
                  >
                    {x.label}
                  </button>
                ))}
              </div>
              {exclusion !== 'NONE' && (
                <p className="mt-2 text-xs text-warn">
                  Switching to Ayushman Vay Vandana can permanently forfeit {exclusion}. We will block auto-switch.
                </p>
              )}
            </div>
            <div className="space-y-2 border border-line bg-canvas p-3 text-xs">
              <label className="flex items-center gap-2">
                <input type="checkbox" checked={hasPmjay} onChange={(e) => setHasPmjay(e.target.checked)} className="accent-steel" />
                I already have a PM-JAY / Ayushman card
              </label>
              <label className="flex items-center gap-2">
                <input type="checkbox" checked={hasAbha} onChange={(e) => setHasAbha(e.target.checked)} className="accent-steel" />
                I have an ABHA ID
              </label>
              <label className="flex items-center gap-2">
                <input type="checkbox" checked={secc} onChange={(e) => setSecc(e.target.checked)} className="accent-steel" />
                SECC / deprivation list (if known, ages 60–69)
              </label>
            </div>
            <div>
              <p className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-mute">Welfare registries</p>
              <div className="flex flex-wrap gap-1">
                {['BOCW', 'ESHRAM', 'ASHA', 'ANGANWADI', 'ESIC'].map((f) => (
                  <button
                    key={f}
                    type="button"
                    onClick={() => toggleWelfare(f)}
                    className={`border px-2.5 py-1.5 text-xs ${
                      welfare.includes(f) ? 'border-amber bg-amber text-white' : 'border-line bg-panel'
                    }`}
                  >
                    {f}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </Panel>
      )}

      {step === 2 && (
        <Panel title="Optional documents" subtitle="PaddleOCR reads images/PDFs in memory, then discards bytes">
          <div className="space-y-3">
            {ocrReady !== null && (
              <StatusChip
                label={ocrReady ? `PaddleOCR ready${ocrDetail ? ` · ${ocrDetail}` : ''}` : `PaddleOCR offline · ${ocrDetail || 'install packages'}`}
                tone={ocrReady ? 'ok' : 'warn'}
              />
            )}
            <div className="flex flex-wrap gap-1">
              {['RATION_CARD', 'AADHAAR', 'CGHS', 'ECHS', 'PRIVATE_POLICY'].map((d) => (
                <button
                  key={d}
                  type="button"
                  onClick={() => setDocType(d)}
                  className={`border px-2.5 py-1.5 text-xs ${
                    docType === d ? 'border-steel bg-steel text-white' : 'border-line bg-panel'
                  }`}
                >
                  {d.replace('_', ' ')}
                </button>
              ))}
            </div>
            <label className="flex cursor-pointer flex-col items-center gap-2 border border-dashed border-line-strong bg-canvas px-4 py-8 hover:border-steel">
              <FileUp size={20} className="text-steel" aria-hidden />
              <span className="text-xs font-medium">Upload {docType.replace('_', ' ').toLowerCase()}</span>
              <input
                type="file"
                className="sr-only"
                accept="image/*,.pdf"
                onChange={(e) => onFile(e.target.files?.[0] ?? null)}
              />
            </label>
            {extractions.length > 0 && (
              <StatusChip label={`${extractions.length} document(s) parsed`} tone="ok" />
            )}
            <p className="text-xs text-mute">You can skip this step and continue with answers only.</p>
          </div>
        </Panel>
      )}

      {step === 3 && (
        <Panel title="Confirm" subtitle="Review before creating your session">
          <dl className="grid gap-2 sm:grid-cols-2 text-sm">
            {[
              ['Age', age],
              ['State', state],
              ['District', district || '—'],
              ['Ration', ration],
              ['Central cover', exclusion],
              ['PM-JAY card', hasPmjay ? 'Yes' : 'No'],
              ['Documents', extractions.length],
            ].map(([k, v]) => (
              <div key={String(k)} className="border border-line px-3 py-2">
                <dt className="text-[10px] uppercase tracking-wider text-mute">{k}</dt>
                <dd className="font-medium text-ink">{String(v)}</dd>
              </div>
            ))}
          </dl>
        </Panel>
      )}

      <div className="flex justify-between gap-2">
        <Button
          variant="ghost"
          disabled={step === 0 || busy}
          onClick={() => setStep((s) => Math.max(0, s - 1))}
          icon={<ArrowLeft size={14} />}
        >
          Back
        </Button>
        {step < STEPS.length - 1 ? (
          <Button variant="primary" onClick={() => setStep((s) => s + 1)} icon={<ArrowRight size={14} />}>
            Continue
          </Button>
        ) : (
          <Button variant="amber" disabled={busy} onClick={() => void submit()}>
            {busy ? 'Saving…' : 'Create session & see eligibility'}
          </Button>
        )}
      </div>
    </div>
  )
}
