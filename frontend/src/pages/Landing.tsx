import { ArrowRight, Building2, HeartPulse, MapPinned, Shield } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { BrandMark } from '../components/BrandMark'
import { Button } from '../components/Button'
import { api, type DashboardMetrics } from '../lib/api'

export function Landing() {
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api
      .metrics()
      .then(setMetrics)
      .catch((e) => setError(e instanceof Error ? e.message : 'Could not load metrics'))
  }, [])

  const highlights = metrics?.highlights ?? []
  const primary = highlights.filter((h) =>
    ['admissions', 'states', 'hospitals_national', 'cover'].includes(h.id),
  )
  const live = metrics?.platform_live

  return (
    <div className="min-h-screen bg-[#f7f8fa] text-ink">
      <header className="border-b border-line bg-white">
        <div className="h-[3px] bg-amber" aria-hidden />
        <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-4">
          <div className="flex items-center gap-3">
            <BrandMark size={32} />
            <div>
              <p className="text-sm font-semibold tracking-wide text-ink">Vruddha Saathi</p>
              <p className="text-xs text-mute">Healthcare schemes for seniors</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Link to="/app">
              <Button variant="ghost">Open console</Button>
            </Link>
            <Link to="/get-started">
              <Button variant="primary">Check eligibility</Button>
            </Link>
          </div>
        </div>
      </header>

      <main>
        {/* Hero — brand first, one CTA, no clutter */}
        <section className="border-b border-line bg-white">
          <div className="mx-auto grid max-w-5xl gap-8 px-4 py-12 md:grid-cols-[1.2fr_0.8fr] md:py-16">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.16em] text-amber-ink">
                National Health Authority aligned
              </p>
              <h1 className="mt-3 text-3xl font-semibold leading-tight tracking-tight text-ink sm:text-4xl">
                Vruddha Saathi
              </h1>
              <p className="mt-3 max-w-md text-base leading-relaxed text-ink-soft">
                Find the lowest out-of-pocket path for hospital care — government schemes first,
                private insurance stacked only where it helps.
              </p>
              <div className="mt-6 flex flex-wrap gap-2">
                <Link to="/get-started">
                  <Button variant="primary" icon={<ArrowRight size={16} />}>
                    Start eligibility check
                  </Button>
                </Link>
                <Link to="/insurance">
                  <Button variant="secondary">Add private insurance</Button>
                </Link>
              </div>
            </div>
            <aside className="flex flex-col justify-center border border-line bg-[#fafbfc] p-5">
              <p className="text-xs font-semibold uppercase tracking-wider text-mute">At a glance</p>
              <ul className="mt-3 space-y-3">
                {[
                  { icon: HeartPulse, text: 'PM-JAY / state scheme pathway' },
                  { icon: Shield, text: 'Private policy co-pay & PED awareness' },
                  { icon: Building2, text: 'Empanelled hospital directory' },
                ].map(({ icon: Icon, text }) => (
                  <li key={text} className="flex items-start gap-2.5 text-sm text-ink-soft">
                    <Icon size={16} className="mt-0.5 shrink-0 text-steel" aria-hidden />
                    {text}
                  </li>
                ))}
              </ul>
            </aside>
          </div>
        </section>

        {/* Metrics strip — readable government dashboard, not dense */}
        <section className="mx-auto max-w-5xl px-4 py-10">
          <div className="mb-5 flex flex-wrap items-end justify-between gap-2">
            <div>
              <h2 className="text-lg font-semibold text-ink">PM-JAY national picture</h2>
              <p className="mt-1 text-sm text-mute">
                Reference figures from public NHA reporting — not a live hospital feed.
              </p>
            </div>
            {live && (
              <p className="text-xs text-mute">
                Platform directory · {live.hospitals_in_directory} hospitals · {live.hbp_packages} packages
              </p>
            )}
          </div>

          {error && (
            <p className="mb-4 border border-[#e0c4c4] bg-danger-soft px-3 py-2 text-sm text-danger">{error}</p>
          )}

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {(primary.length ? primary : [1, 2, 3, 4].map((i) => ({ id: String(i), label: '…', value: '—', hint: '' }))).map(
              (card) => (
                <article key={card.id} className="border border-line bg-white p-4">
                  <p className="text-xs text-mute">{card.label}</p>
                  <p className="mt-2 text-2xl font-semibold tracking-tight text-steel">{card.value}</p>
                  {'hint' in card && card.hint ? (
                    <p className="mt-2 text-[11px] leading-snug text-mute">{card.hint}</p>
                  ) : null}
                </article>
              ),
            )}
          </div>

          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            <article className="flex items-center gap-3 border border-line bg-white p-4">
              <MapPinned className="shrink-0 text-amber" size={20} aria-hidden />
              <div>
                <p className="text-sm font-medium text-ink">
                  {live?.states_in_directory ?? '—'} states loaded on this platform
                </p>
                <p className="text-xs text-mute">
                  {(live?.state_codes || []).join(', ') || 'Run Pipeline after setup to expand'}
                </p>
              </div>
            </article>
            <article className="flex items-center gap-3 border border-line bg-white p-4">
              <Building2 className="shrink-0 text-steel" size={20} aria-hidden />
              <div>
                <p className="text-sm font-medium text-ink">
                  {live?.hospitals_in_directory ?? '—'} hospitals in local directory
                </p>
                <p className="text-xs text-mute">
                  {live
                    ? `${live.hospitals_public} public · ${live.hospitals_private} private · ${live.hospitals_nabh} NABH`
                    : 'Awaiting metrics'}
                </p>
              </div>
            </article>
          </div>

          {metrics?.national_reference?.source ? (
            <p className="mt-4 text-[11px] leading-relaxed text-mute">
              Source note: {String(metrics.national_reference.source)} ({String(metrics.national_reference.as_of)})
            </p>
          ) : null}
        </section>

        {/* How it works */}
        <section className="border-t border-line bg-white">
          <div className="mx-auto max-w-5xl px-4 py-10">
            <h2 className="text-lg font-semibold text-ink">How eligibility works here</h2>
            <p className="mt-1 max-w-xl text-sm text-mute">
              DigiLocker is not required. A short walkthrough captures the same fields hospitals and
              SHA desks use for PM-JAY checks.
            </p>
            <ol className="mt-6 grid gap-3 sm:grid-cols-3">
              {[
                { n: '1', t: 'Tell us about you', d: 'Age, state, ration category, CGHS/ECHS if any.' },
                { n: '2', t: 'Add insurance (optional)', d: 'Senior policy co-pay, room rent, PED waiting.' },
                { n: '3', t: 'See two pathways', d: 'Best hybrid stack vs pure government cashless.' },
              ].map((s) => (
                <li key={s.n} className="border border-line bg-[#fafbfc] p-4">
                  <span className="inline-flex h-7 w-7 items-center justify-center border border-steel bg-steel text-xs font-semibold text-white">
                    {s.n}
                  </span>
                  <p className="mt-3 text-sm font-semibold text-ink">{s.t}</p>
                  <p className="mt-1 text-xs leading-relaxed text-mute">{s.d}</p>
                </li>
              ))}
            </ol>
            <div className="mt-6">
              <Link to="/get-started">
                <Button variant="amber">Begin walkthrough</Button>
              </Link>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-line bg-white">
        <div className="mx-auto flex max-w-5xl flex-col gap-1 px-4 py-5 text-xs text-mute sm:flex-row sm:justify-between">
          <p>Informational only — not medical advice. Confirm benefits at the hospital Ayushman Mitra desk.</p>
          <p>Vruddha Saathi · scheme + insurance pathways</p>
        </div>
      </footer>
    </div>
  )
}
