import { Play, RefreshCw } from 'lucide-react'
import { useState } from 'react'
import { Button } from '../components/Button'
import { GraphicRail } from '../components/GraphicRail'
import { Panel } from '../components/Panel'
import { StatusChip } from '../components/StatusChip'
import { StateSelect } from '../components/StateSelect'
import { api } from '../lib/api'
import { INDIA_STATES } from '../lib/states'

export function Pipeline() {
  const [state, setState] = useState('MH')
  const [busy, setBusy] = useState(false)
  const [log, setLog] = useState<Record<string, unknown> | null>(null)
  const [error, setError] = useState<string | null>(null)

  async function run() {
    setBusy(true)
    setError(null)
    try {
      const res = await api.runScrapers(state)
      setLog(res)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Scraper run failed')
    } finally {
      setBusy(false)
    }
  }

  async function seedAll() {
    setBusy(true)
    setError(null)
    try {
      const res = await api.seedAllStates()
      setLog(res)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Seed all states failed')
    } finally {
      setBusy(false)
    }
  }

  const results = (log?.results ?? {}) as Record<string, { status: string; count: number; error?: string }>

  return (
    <div className="animate-in space-y-5">
      <div className="grid gap-4 lg:grid-cols-[1.2fr_0.6fr]">
        <div>
          <h1 className="text-xl font-semibold text-ink">Scraper pipeline</h1>
          <p className="mt-1 text-sm text-mute">
            PM-JAY HBP, empanelled hospitals, and IRDAI senior CIS ingestion.
          </p>
        </div>
        <GraphicRail className="hidden h-24 lg:block" />
      </div>

      <Panel title="Run ingestion" subtitle="Playwright / httpx + BeautifulSoup · seed fallback when portals block bots">
        <div className="flex flex-wrap items-end gap-3">
          <div className="min-w-[240px] flex-1">
            <p className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-mute">
              State focus ({INDIA_STATES.length} States & UTs)
            </p>
            <StateSelect value={state} onChange={setState} />
          </div>
          <Button variant="primary" disabled={busy} onClick={() => void run()} icon={<Play size={15} />}>
            {busy ? 'Running…' : `Scrape ${state}`}
          </Button>
          <Button variant="secondary" disabled={busy} onClick={() => void seedAll()}>
            Seed all states
          </Button>
          {log && (
            <Button variant="ghost" onClick={() => setLog(null)} icon={<RefreshCw size={14} />}>
              Clear log
            </Button>
          )}
        </div>
      </Panel>

      {error && (
        <div className="border border-[#e0c4c4] bg-danger-soft px-3 py-2 text-sm text-danger">{error}</div>
      )}

      {log && (
        <div className="grid gap-3 sm:grid-cols-3">
          {Object.entries(results).map(([name, r]) => (
            <article key={name} className="border border-line bg-panel p-4">
              <div className="flex items-center justify-between gap-2">
                <p className="font-mono-data text-xs text-mute">{name}</p>
                <StatusChip
                  label={r.status}
                  tone={r.status === 'success' ? 'ok' : r.status === 'failed' ? 'danger' : 'warn'}
                />
              </div>
              <p className="mt-3 font-mono-data text-2xl font-semibold text-ink">{r.count}</p>
              <p className="text-[11px] uppercase tracking-wider text-mute">records upserted</p>
              {r.error && <p className="mt-2 text-[11px] text-warn">{r.error}</p>}
            </article>
          ))}
        </div>
      )}

      <Panel title="Pipeline stages" subtitle="Scheduled ingestion targets">
        <ol className="space-y-0">
          {[
            ['01', 'pmjay.gov.in / myscheme / SHA portals', 'HBP master + circulars'],
            ['02', 'hospitals.pmjay.gov.in', 'Empanelled directory by state/district'],
            ['03', 'IRDAI CIS + insurer portals', 'Senior co-pay, room rent, PED, STU'],
          ].map(([n, src, out], i, arr) => (
            <li key={n} className="grid grid-cols-[48px_1fr] gap-3">
              <div className="flex flex-col items-center">
                <span className="font-mono-data flex h-8 w-8 items-center justify-center border border-steel bg-steel-soft text-xs text-steel">
                  {n}
                </span>
                {i < arr.length - 1 && <span className="w-px flex-1 bg-line" />}
              </div>
              <div className={`pb-4 ${i < arr.length - 1 ? '' : ''}`}>
                <p className="text-sm font-medium text-ink">{src}</p>
                <p className="text-xs text-mute">{out}</p>
              </div>
            </li>
          ))}
        </ol>
      </Panel>
    </div>
  )
}
