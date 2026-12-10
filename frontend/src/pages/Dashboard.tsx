import { ArrowRight, ShieldCheck, Wallet } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Button } from '../components/Button'
import { Panel } from '../components/Panel'
import { StatusChip } from '../components/StatusChip'
import { api, readSessionLocal } from '../lib/api'

export function Dashboard() {
  const local = readSessionLocal()
  const [eligibility, setEligibility] = useState<Record<string, unknown> | null>(null)
  const [policyCount, setPolicyCount] = useState(0)
  const [dbHint, setDbHint] = useState<string | null>(null)

  useEffect(() => {
    api.dbStatus().then((s) => {
      setDbHint(s.configured ? 'Supabase connected' : 'Local mode (JSON) — optional Supabase later')
    }).catch(() => null)

    if (!local.sessionId) return
    api
      .getSession(local.sessionId)
      .then((s) => {
        setEligibility(s.eligibility)
        setPolicyCount(s.private_policies?.length ?? 0)
        if (s.profile) sessionStorage.setItem('vs_profile', JSON.stringify(s.profile))
      })
      .catch(() => setEligibility(null))
  }, [local.sessionId])

  const profile = local.profile

  return (
    <div className="animate-in space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-ink">Your dashboard</h1>
          <p className="mt-1 text-sm text-mute">Scheme eligibility and next actions for this session.</p>
        </div>
        {dbHint && <StatusChip label={dbHint} tone="neutral" />}
      </div>

      {!local.sessionId ? (
        <Panel title="No session yet">
          <p className="text-sm text-ink-soft">
            Start the walkthrough to estimate PM-JAY / state scheme eligibility from your details.
          </p>
          <Link to="/get-started" className="mt-4 inline-block">
            <Button variant="primary">Check eligibility</Button>
          </Link>
        </Panel>
      ) : (
        <>
          <div className="grid gap-3 sm:grid-cols-3">
            <article className="border border-line bg-panel p-4">
              <p className="text-xs text-mute">Profile</p>
              <p className="mt-1 text-lg font-semibold text-ink">
                Age {String(profile?.age_years ?? '—')} · {String(profile?.state_code ?? '—')}
              </p>
              <p className="mt-1 text-xs text-mute">
                Ration {String(profile?.ration_category ?? '—')} · {String(profile?.exclusion_type ?? 'NONE')}
              </p>
            </article>
            <article className="border border-line bg-panel p-4">
              <p className="text-xs text-mute">PM-JAY / state</p>
              <p className="mt-1 text-lg font-semibold text-ink">
                {eligibility?.eligible_pmjay ? 'Likely eligible' : 'Needs review'}
              </p>
              <p className="mt-1 text-xs text-mute">
                {eligibility?.eligible_state_scheme
                  ? `State scheme: ${String(eligibility.state_scheme_code)}`
                  : 'No state unlock from current answers'}
              </p>
            </article>
            <article className="border border-line bg-panel p-4">
              <p className="text-xs text-mute">Private policies</p>
              <p className="mt-1 text-lg font-semibold text-ink">{policyCount} on file</p>
              <Link to="/insurance" className="mt-1 inline-flex items-center gap-1 text-xs font-medium text-steel">
                Manage <ArrowRight size={12} />
              </Link>
            </article>
          </div>

          {eligibility && (
            <Panel title="Eligibility reasons" subtitle="Deterministic rules — not an NHA live BIS query">
              <ul className="space-y-1.5">
                {(Array.isArray(eligibility.reasons) ? (eligibility.reasons as string[]) : []).map((r) => (
                  <li key={r} className="flex gap-2 border border-line bg-canvas px-3 py-2 text-xs text-ink-soft">
                    <ShieldCheck size={14} className="mt-0.5 shrink-0 text-steel" aria-hidden />
                    {r}
                  </li>
                ))}
              </ul>
              {Array.isArray(eligibility.veto_messages) && (eligibility.veto_messages as string[]).length > 0 && (
                <div className="mt-3 border border-[#e0c4c4] bg-danger-soft px-3 py-2 text-xs text-danger">
                  {(eligibility.veto_messages as string[]).map((m) => (
                    <p key={m}>{m}</p>
                  ))}
                </div>
              )}
            </Panel>
          )}

          <div className="grid gap-3 sm:grid-cols-2">
            <Link
              to="/assess"
              className="border border-line bg-panel p-4 transition-colors hover:border-steel"
            >
              <p className="text-sm font-semibold text-ink">Run dual pathways</p>
              <p className="mt-1 text-xs text-mute">Pathway A hybrid stack · Pathway B government cashless</p>
            </Link>
            <Link
              to="/insurance"
              className="border border-line bg-panel p-4 transition-colors hover:border-steel"
            >
              <p className="flex items-center gap-1.5 text-sm font-semibold text-ink">
                <Wallet size={15} aria-hidden /> Private insurance
              </p>
              <p className="mt-1 text-xs text-mute">Add CIS-based senior policies & Super Top-Ups</p>
            </Link>
          </div>
        </>
      )}
    </div>
  )
}
