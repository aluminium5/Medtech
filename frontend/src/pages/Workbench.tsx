import { ArrowRight, ShieldAlert, Sparkles } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Button } from '../components/Button'
import { GraphicRail } from '../components/GraphicRail'
import { Panel } from '../components/Panel'
import { StatusChip } from '../components/StatusChip'

const actions = [
  {
    to: '/verify',
    title: 'Verify identity',
    body: 'DigiLocker OAuth or in-memory OCR — masked Aadhaar only.',
    cue: 'Start here',
  },
  {
    to: '/assess',
    title: 'Run dual pathways',
    body: 'Deterministic Pathway A (optimal stack) and Pathway B (govt cashless).',
    cue: 'Core engine',
  },
  {
    to: '/hospitals',
    title: 'Empanelled hospitals',
    body: 'Filter by state, district, specialty, NABH, public/private.',
    cue: 'Directory',
  },
]

export function Workbench() {
  return (
    <div className="animate-in space-y-6">
      <div className="grid gap-4 lg:grid-cols-[1.4fr_0.7fr]">
        <section className="relative overflow-hidden border border-line clinic-wash">
          <div className="absolute inset-0 surface-grid opacity-35" />
          <div className="relative grid gap-6 p-6 sm:p-8 md:grid-cols-[1fr_auto]">
            <div>
              <StatusChip label="Ages 60+ · hospital cover" tone="amber" />
              <h1 className="mt-3 max-w-xl text-2xl font-semibold tracking-tight text-ink sm:text-3xl">
                Vruddha Saathi
              </h1>
              <p className="mt-2 max-w-lg text-sm leading-relaxed text-ink-soft">
                Street-smart healthcare scheme and insurance optimization for Indian seniors —
                maximum benefit route, plus a zero/low-cost government fallback.
              </p>
              <div className="mt-5 flex flex-wrap gap-2">
                <Link to="/assess">
                  <Button variant="primary" icon={<ArrowRight size={15} />}>
                    Open assessment
                  </Button>
                </Link>
                <Link to="/verify">
                  <Button variant="secondary" icon={<ShieldAlert size={15} />}>
                    Verify user
                  </Button>
                </Link>
              </div>
            </div>
            <div className="hidden w-36 md:block">
              <GraphicRail className="h-44 w-full" />
            </div>
          </div>
          <div className="relative grid grid-cols-3 divide-x divide-line border-t border-line">
            {[
              { k: 'Pathway A', v: 'Max benefit stack' },
              { k: 'Pathway B', v: 'Govt cashless' },
              { k: 'Guardrail', v: 'CGHS forfeiture veto' },
            ].map((row) => (
              <div key={row.k} className="bg-canvas/60 px-3 py-3 sm:px-4">
                <p className="font-mono-data text-[10px] uppercase tracking-wider text-mute">{row.k}</p>
                <p className="mt-0.5 text-xs font-medium text-ink">{row.v}</p>
              </div>
            ))}
          </div>
        </section>

        <Panel title="Next action" subtitle="Deadline-style priority for this session">
          <div className="space-y-3">
            <div className="border border-amber/40 bg-amber-soft px-3 py-2.5">
              <p className="flex items-center gap-1.5 text-xs font-semibold text-amber-ink">
                <Sparkles size={13} aria-hidden /> Verify before optimize
              </p>
              <p className="mt-1 text-xs text-ink-soft">
                Pull DigiLocker demographics or upload ration / CGHS docs so eligibility rules fire correctly.
              </p>
            </div>
            <Link to="/verify" className="block">
              <Button className="w-full" variant="amber">
                Go to verification
              </Button>
            </Link>
          </div>
        </Panel>
      </div>

      <div className="grid gap-3 sm:grid-cols-3">
        {actions.map((a) => (
          <Link
            key={a.to}
            to={a.to}
            className="group border border-line bg-panel p-4 transition-colors hover:border-steel hover:bg-steel-soft/40"
          >
            <StatusChip label={a.cue} tone="neutral" />
            <h2 className="mt-3 text-sm font-semibold text-ink group-hover:text-steel">{a.title}</h2>
            <p className="mt-1 text-xs leading-relaxed text-mute">{a.body}</p>
            <span className="mt-3 inline-flex items-center gap-1 text-xs font-medium text-steel">
              Open <ArrowRight size={12} aria-hidden />
            </span>
          </Link>
        ))}
      </div>

      <Panel title="Hard guardrails" subtitle="Engine will not derail these rules">
        <ul className="grid gap-2 sm:grid-cols-2">
          {[
            'CGHS / ECHS / CAPF → permanent one-time choice veto for Ayushman Vay Vandana',
            'No LLM financial math — co-pay, room-rent, STU deductible are code-only',
            'Zero raw PII persistence — hashed / masked identifiers only',
            'PED covered Day 1 under PM-JAY / MJPJAY / Vay Vandana',
          ].map((item) => (
            <li key={item} className="flex gap-2 border border-line bg-canvas px-3 py-2 text-xs text-ink-soft">
              <span className="mt-0.5 font-mono-data text-amber" aria-hidden>
                ▸
              </span>
              {item}
            </li>
          ))}
        </ul>
      </Panel>
    </div>
  )
}
