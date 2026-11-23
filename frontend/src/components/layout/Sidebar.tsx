
import {
  ShieldCheck,
  LayoutDashboard,
  FolderKanban,
  ScanSearch,
  Bug,
  FileBarChart,
  Settings,
  ChevronLeft,
} from 'lucide-react'

import type { ApplicationSettings } from '../../services/settings'

export type Page =
  | 'Overview'
  | 'Projects'
  | 'Scans'
  | 'Findings'
  | 'Reports'
  | 'Settings'

interface SidebarProps {
  activePage: Page
  onNavigate: (page: Page) => void
  settings: ApplicationSettings | null
  loadingSettings: boolean
}

const navigation = [
  { name: 'Overview', icon: LayoutDashboard },
  { name: 'Projects', icon: FolderKanban },
  { name: 'Scans', icon: ScanSearch },
  { name: 'Findings', icon: Bug },
  { name: 'Reports', icon: FileBarChart },
  { name: 'Settings', icon: Settings },
] as const

function Sidebar({
  activePage,
  onNavigate,
  settings,
  loadingSettings,
}: SidebarProps) {
  const semgrepEnabled = settings?.semgrep_enabled ?? false
  const trivyEnabled = settings?.trivy_enabled ?? false

  const enabledCount =
    Number(semgrepEnabled) + Number(trivyEnabled)

  let engineStatus = 'Settings unavailable'
  let statusColor = 'bg-red-400'
  let engineDescription = 'Unable to load scanner configuration'

  if (loadingSettings) {
    engineStatus = 'Loading configuration'
    statusColor = 'bg-amber-400'
    engineDescription = 'Checking security scanners'
  } else if (settings) {
    if (enabledCount === 2) {
      engineStatus = 'Both scanners enabled'
      statusColor = 'bg-emerald-400'
      engineDescription = 'Semgrep & Trivy active'
    } else if (semgrepEnabled) {
      engineStatus = 'Semgrep enabled'
      statusColor = 'bg-emerald-400'
      engineDescription = 'Trivy disabled'
    } else if (trivyEnabled) {
      engineStatus = 'Trivy enabled'
      statusColor = 'bg-emerald-400'
      engineDescription = 'Semgrep disabled'
    } else {
      engineStatus = 'No scanners enabled'
      statusColor = 'bg-red-400'
      engineDescription = 'Security scans are blocked'
    }
  }

  return (
    <aside className="fixed inset-y-0 left-0 z-40 flex w-[250px] flex-col border-r border-slate-800 bg-[#111827] text-slate-300">

      {/* Brand */}
      <div className="flex h-[76px] items-center gap-3 border-b border-slate-800 px-6">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-600">
          <ShieldCheck size={23} className="text-white" />
        </div>

        <div>
          <h1 className="text-lg font-bold tracking-tight text-white">
            SecureRelease
          </h1>
          <p className="text-[10px] tracking-[0.18em] text-slate-400">
            SECURITY PLATFORM
          </p>
        </div>
      </div>

      {/* Workspace */}
      <div className="px-5 pb-3 pt-7">
        <p className="mb-3 px-2 text-[10px] font-semibold uppercase tracking-[0.16em] text-slate-500">
          Workspace
        </p>

        <nav className="space-y-1">
          {navigation.map(({ name, icon: Icon }) => {
            const isActive = activePage === name

            return (
              <button
                key={name}
                type="button"
                onClick={() => onNavigate(name)}
                aria-current={isActive ? 'page' : undefined}
                className={`flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-blue-600/15 text-blue-400'
                    : 'text-slate-400 hover:bg-slate-800 hover:text-white'
                }`}
              >
                <Icon size={18} strokeWidth={1.8} />
                <span>{name}</span>

                {isActive && (
                  <span className="ml-auto h-1.5 w-1.5 rounded-full bg-blue-400" />
                )}
              </button>
            )
          })}
        </nav>
      </div>

      {/* Bottom section */}
      <div className="mt-auto border-t border-slate-800 p-5">
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-3">
          <div className="flex items-center gap-2">
            <span className={`h-2 w-2 rounded-full ${statusColor}`} />
            <span className="text-xs font-medium text-slate-300">
              Security engine
            </span>
          </div>

          <p className="mt-2 text-xs font-medium text-slate-300">
            {engineStatus}
          </p>

          <p className="mt-1 text-[11px] text-slate-500">
            {engineDescription}
          </p>
        </div>

        <div className="mt-4 flex items-center justify-between px-1 text-[11px] text-slate-500">
          <span>SecureRelease v0.1.0</span>
          <ChevronLeft size={15} />
        </div>
      </div>
    </aside>
  )
}

export default Sidebar
