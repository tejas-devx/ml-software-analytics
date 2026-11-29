import { useEffect, useState } from 'react'
import { Link, NavLink, Outlet } from 'react-router-dom'
import {
  FileSpreadsheet,
  FileText,
  FolderArchive,
  Gauge,
  Info,
  LayoutDashboard,
  Menu,
  ShieldAlert,
  Sparkles,
  X,
} from 'lucide-react'
import BackendStatus from './BackendStatus'

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/projects', label: 'Projects', icon: FolderArchive },
  { to: '/analysis', label: 'CSV Analysis', icon: FileSpreadsheet },
  { to: '/predict', label: 'Risk Prediction', icon: Gauge },
  { to: '/reports', label: 'Reports Hub', icon: FileText },
]

function SidebarContent({ onNavigate }) {
  return (
    <div className="flex h-full flex-col">
      <Link
        to="/"
        onClick={onNavigate}
        className="flex h-16 items-center gap-3 px-5 transition-opacity hover:opacity-90"
        title="Return to System Overview"
      >
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-iris-400 text-ink-950 shadow-sm shadow-iris-500/30">
          <ShieldAlert className="h-5 w-5" aria-hidden="true" />
        </div>
        <div className="leading-tight">
          <p className="text-sm font-semibold tracking-tight text-ink-50">Project Analytics</p>
          <p className="text-xs text-ink-400">Software ML platform</p>
        </div>
      </Link>

      <nav className="flex-1 px-3 pb-4 pt-3" aria-label="Main">
        <p className="mb-2 px-3 text-[11px] font-medium uppercase tracking-wider text-ink-500">
          Analytics Workspace
        </p>
        <div className="space-y-1">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={onNavigate}
              className={({ isActive }) =>
                `relative flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-iris-400/10 text-iris-300'
                    : 'text-ink-300 hover:bg-ink-800 hover:text-ink-50'
                }`
              }
            >
              {({ isActive }) => (
                <>
                  {isActive && (
                    <span
                      className="absolute inset-y-1.5 left-0 w-0.5 rounded-full bg-iris-400"
                      aria-hidden="true"
                    />
                  )}
                  <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                  {label}
                </>
              )}
            </NavLink>
          ))}
        </div>
      </nav>

      <div className="space-y-2 p-3">
        <Link
          to="/"
          onClick={onNavigate}
          className="flex items-center gap-2 rounded-lg border border-ink-800/80 bg-ink-950/60 px-3 py-2 text-xs font-medium text-ink-400 transition-colors hover:border-iris-400/40 hover:bg-iris-400/10 hover:text-iris-300"
        >
          <Sparkles className="h-3.5 w-3.5 text-iris-400 shrink-0" />
          <span>System Overview & Methodology</span>
        </Link>

        <div className="flex gap-2.5 rounded-lg border border-ink-700/60 bg-ink-850/80 p-3">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-ink-400" aria-hidden="true" />
          <p className="text-[11px] leading-relaxed text-ink-400">
            Scores are screening estimates from software metrics. They indicate relative risk,
            not confirmed defects.
          </p>
        </div>
      </div>
    </div>
  )
}

export default function AppLayout() {
  const [menuOpen, setMenuOpen] = useState(false)

  useEffect(() => {
    if (!menuOpen) return undefined
    const onKey = (event) => {
      if (event.key === 'Escape') setMenuOpen(false)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [menuOpen])

  return (
    <div className="min-h-screen">
      {/* Desktop sidebar - hidden completely during print */}
      <aside className="hidden border-r border-ink-800 bg-ink-900 lg:fixed lg:inset-y-0 lg:flex lg:w-64 lg:flex-col print:hidden">
        <SidebarContent />
      </aside>

      {/* Mobile drawer */}
      {menuOpen && (
        <div className="fixed inset-0 z-40 lg:hidden print:hidden" role="dialog" aria-modal="true" aria-label="Navigation">
          <div
            className="absolute inset-0 bg-ink-950/70"
            onClick={() => setMenuOpen(false)}
            aria-hidden="true"
          />
          <aside className="relative h-full w-64 border-r border-ink-800 bg-ink-900 shadow-2xl">
            <button
              type="button"
              onClick={() => setMenuOpen(false)}
              className="absolute right-3 top-4 rounded-md p-1 text-ink-400 hover:bg-ink-800 hover:text-ink-50"
              aria-label="Close navigation"
            >
              <X className="h-5 w-5" aria-hidden="true" />
            </button>
            <SidebarContent onNavigate={() => setMenuOpen(false)} />
          </aside>
        </div>
      )}

      <div className="lg:pl-64 print:pl-0">
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between gap-3 border-b border-ink-800 bg-ink-950/95 px-4 sm:px-6 print:hidden">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMenuOpen(true)}
              className="rounded-md p-1.5 text-ink-300 hover:bg-ink-800 hover:text-ink-50 lg:hidden"
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" aria-hidden="true" />
            </button>
            <span className="text-sm font-semibold text-ink-50 lg:hidden">Project Analytics</span>
          </div>
          <BackendStatus />
        </header>

        <main className="mx-auto w-full max-w-7xl px-4 py-6 sm:px-6 lg:px-8 lg:py-8 print:max-w-none print:p-0 print:m-0">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
