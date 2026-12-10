import { Search } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Button } from '../components/Button'
import { Panel } from '../components/Panel'
import { StatusChip } from '../components/StatusChip'
import { api, inr } from '../lib/api'

export function Schemes() {
  const [q, setQ] = useState('')
  const [items, setItems] = useState<Record<string, unknown>[]>([])
  const [cis, setCis] = useState<Record<string, unknown>[]>([])
  const [busy, setBusy] = useState(false)
  const [tab, setTab] = useState<'hbp' | 'cis'>('hbp')
  const [error, setError] = useState<string | null>(null)

  async function load(query?: string) {
    setBusy(true)
    setError(null)
    try {
      const [pkgs, policies] = await Promise.all([api.packages(query), api.cis()])
      setItems(pkgs.items)
      setCis(policies.items)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load')
    } finally {
      setBusy(false)
    }
  }

  useEffect(() => {
    void load()
  }, [])

  return (
    <div className="animate-in space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-ink">Schemes & CIS</h1>
        <p className="mt-1 text-sm text-mute">HBP packages and IRDAI senior policy Customer Information Sheets.</p>
      </div>

      <div className="flex flex-wrap gap-1.5">
        <button
          type="button"
          onClick={() => setTab('hbp')}
          className={`border px-3 py-2 text-sm font-medium ${
            tab === 'hbp' ? 'border-steel bg-steel text-white' : 'border-line bg-panel text-ink-soft'
          }`}
        >
          HBP packages
        </button>
        <button
          type="button"
          onClick={() => setTab('cis')}
          className={`border px-3 py-2 text-sm font-medium ${
            tab === 'cis' ? 'border-steel bg-steel text-white' : 'border-line bg-panel text-ink-soft'
          }`}
        >
          Private CIS
        </button>
      </div>

      {error && (
        <div className="border border-[#e0c4c4] bg-danger-soft px-3 py-2 text-sm text-danger">{error}</div>
      )}

      {tab === 'hbp' && (
        <Panel
          title="Health Benefit Package master"
          subtitle="Scraped / seeded PM-JAY & state rates"
          action={
            <form
              className="flex gap-1"
              onSubmit={(e) => {
                e.preventDefault()
                void load(q)
              }}
            >
              <input
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder="Search specialty or name"
                className="field max-w-xs"
              />
              <Button type="submit" variant="secondary" icon={<Search size={14} />} disabled={busy}>
                Search
              </Button>
            </form>
          }
        >
          <div className="overflow-x-auto">
            <table className="w-full min-w-[640px] border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-line bg-canvas text-[11px] uppercase tracking-wider text-mute">
                  <th className="px-2 py-2 font-medium">Code</th>
                  <th className="px-2 py-2 font-medium">Package</th>
                  <th className="px-2 py-2 font-medium">Specialty</th>
                  <th className="px-2 py-2 font-medium">Tier-1</th>
                  <th className="px-2 py-2 font-medium">Scheme</th>
                </tr>
              </thead>
              <tbody>
                {items.map((row) => (
                  <tr key={String(row.package_code)} className="border-b border-line hover:bg-steel-soft/40">
                    <td className="font-mono-data px-2 py-2 text-xs text-steel">{String(row.package_code)}</td>
                    <td className="px-2 py-2 text-xs text-ink">
                      {String(row.package_name)}
                      {row.is_unspecified_pkg ? (
                        <StatusChip className="ml-2" label="Unspecified" tone="warn" />
                      ) : null}
                    </td>
                    <td className="px-2 py-2 text-xs text-mute">{String(row.specialty)}</td>
                    <td className="font-mono-data px-2 py-2 text-xs">{inr(Number(row.tier1_rate_inr))}</td>
                    <td className="font-mono-data px-2 py-2 text-xs">{String(row.state_scheme_code)}</td>
                  </tr>
                ))}
                {items.length === 0 && (
                  <tr>
                    <td colSpan={5} className="px-2 py-8 text-center text-xs text-mute">
                      {busy ? 'Loading…' : 'No packages — run Pipeline scrape first.'}
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </Panel>
      )}

      {tab === 'cis' && (
        <Panel title="Senior policy CIS" subtitle="Co-pay, room rent, PED waiting">
          <div className="grid gap-2 sm:grid-cols-2">
            {cis.map((p) => (
              <article key={`${p.insurer_name}-${p.product_name}`} className="border border-line bg-canvas p-3">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="text-xs font-semibold text-ink">{String(p.product_name)}</p>
                    <p className="text-[11px] text-mute">{String(p.insurer_name)}</p>
                  </div>
                  {p.is_super_topup ? <StatusChip label="Super Top-Up" tone="amber" /> : null}
                </div>
                <dl className="mt-3 grid grid-cols-2 gap-2 text-[11px]">
                  <div>
                    <dt className="text-mute">Senior co-pay</dt>
                    <dd className="font-mono-data text-ink">{String(p.senior_copay_pct)}%</dd>
                  </div>
                  <div>
                    <dt className="text-mute">PED wait</dt>
                    <dd className="font-mono-data text-ink">{String(p.ped_waiting_months)} mo</dd>
                  </div>
                  <div>
                    <dt className="text-mute">Room cap</dt>
                    <dd className="font-mono-data text-ink">
                      {p.room_rent_cap_inr ? inr(Number(p.room_rent_cap_inr)) : p.room_rent_pct_si ? `${p.room_rent_pct_si}% SI` : '—'}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-mute">UIN</dt>
                    <dd className="font-mono-data truncate text-ink">{String(p.product_uin || '—')}</dd>
                  </div>
                </dl>
              </article>
            ))}
            {cis.length === 0 && (
              <p className="col-span-2 py-8 text-center text-xs text-mute">
                {busy ? 'Loading…' : 'No CIS records — run Pipeline scrape first.'}
              </p>
            )}
          </div>
        </Panel>
      )}
    </div>
  )
}
