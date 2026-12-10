import {
  Activity,
  Building2,
  FileSpreadsheet,
  LayoutDashboard,
  Route,
  ShieldPlus,
  Wallet,
} from 'lucide-react'
import { Link, NavLink, Outlet } from 'react-router-dom'
import { BrandMark } from './BrandMark'

const nav = [
  { to: '/app', label: 'Dashboard', icon: LayoutDashboard, end: true },
  { to: '/get-started', label: 'Eligibility', icon: ShieldPlus },
  { to: '/insurance', label: 'Insurance', icon: Wallet },
  { to: '/assess', label: 'Pathways', icon: Route },
  { to: '/schemes', label: 'Schemes', icon: FileSpreadsheet },
  { to: '/hospitals', label: 'Hospitals', icon: Building2 },
  { to: '/pipeline', label: 'Data', icon: Activity },
]

export function Layout() {
  return (
    <div className="min-h-screen bg-canvas">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:left-3 focus:top-3 focus:z-50 focus:bg-panel focus:px-3 focus:py-2"
      >
        Skip to content
      </a>

      <header className="sticky top-0 z-40 border-b border-line bg-white/95 backdrop-blur-sm">
        <div className="h-[3px] bg-amber" aria-hidden />
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3">
          <Link to="/" className="flex items-center gap-3">
            <BrandMark size={28} />
            <div>
              <p className="text-sm font-semibold text-ink">Vruddha Saathi</p>
              <p className="text-xs text-mute">Schemes · insurance · hospitals</p>
            </div>
          </Link>
          <Link to="/" className="hidden text-xs font-medium text-steel hover:underline sm:inline">
            Public home
          </Link>
        </div>
        <nav
          aria-label="Primary"
          className="mx-auto flex max-w-6xl gap-0 overflow-x-auto border-t border-line px-2"
        >
          {nav.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `inline-flex shrink-0 items-center gap-1.5 border-b-2 px-3 py-2.5 text-sm transition-colors ${
                  isActive
                    ? 'border-steel text-steel'
                    : 'border-transparent text-mute hover:border-line-strong hover:text-ink'
                }`
              }
            >
              <Icon size={15} strokeWidth={1.75} aria-hidden />
              {label}
            </NavLink>
          ))}
        </nav>
      </header>

      <main id="main" className="mx-auto max-w-6xl px-4 py-6">
        <Outlet />
      </main>

      <footer className="border-t border-line bg-white">
        <div className="mx-auto flex max-w-6xl flex-col gap-1 px-4 py-4 text-xs text-mute sm:flex-row sm:justify-between">
          <p>Informational only — confirm at hospital / SHA desk.</p>
          <p>Walkthrough eligibility · hybrid pathways</p>
        </div>
      </footer>
    </div>
  )
}
