
import { useState } from 'react'
import {
  Settings as SettingsIcon,
  ShieldCheck,
  ScanSearch,
  RefreshCw,
  AlertCircle,
  CheckCircle2,
  AlertTriangle,
} from 'lucide-react'

import type {
  ApplicationSettings,
  ApplicationSettingsUpdate,
} from '../services/settings'

interface SettingsProps {
  settings: ApplicationSettings | null
  loading: boolean
  onUpdate: (
    updates: ApplicationSettingsUpdate,
  ) => Promise<ApplicationSettings>
}

function Settings({
  settings,
  loading,
  onUpdate,
}: SettingsProps) {
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  async function handleToggle(
    scanner: 'semgrep_enabled' | 'trivy_enabled',
    enabled: boolean,
  ) {
    try {
      setSaving(true)
      setError('')
      setSuccess('')

      await onUpdate({ [scanner]: enabled })

      setSuccess(
        `${scanner === 'semgrep_enabled' ? 'Semgrep' : 'Trivy'} ${
          enabled ? 'enabled' : 'disabled'
        } successfully.`,
      )
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to update scanner settings.',
      )
    } finally {
      setSaving(false)
    }
  }

  const enabledCount = settings
    ? Number(settings.semgrep_enabled) +
      Number(settings.trivy_enabled)
    : 0

  return (
    <div className="space-y-7">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="flex items-center gap-2">
            <SettingsIcon className="text-blue-600" size={23} />
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">
              Application Settings
            </h1>
          </div>

          <p className="mt-1 text-sm text-slate-500">
            Configure the security scanners used during application scans.
          </p>
        </div>

        <div className="flex items-center gap-2 rounded-lg border border-blue-100 bg-blue-50 px-3 py-2">
          <ShieldCheck size={17} className="text-blue-600" />
          <span className="text-xs font-semibold text-blue-700">
            Global configuration
          </span>
        </div>
      </div>

      {error && (
        <div className="flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          <AlertCircle size={18} className="mt-0.5 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {success && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-700">
          <CheckCircle2 size={18} />
          {success}
        </div>
      )}

      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="rounded-lg bg-blue-50 p-2.5">
            <ScanSearch size={21} className="text-blue-600" />
          </div>

          <div>
            <h2 className="font-semibold text-slate-900">
              Security scanner configuration
            </h2>
            <p className="text-xs text-slate-500">
              Enable or disable individual scanners for future scans.
            </p>
          </div>
        </div>

        {loading || !settings ? (
          <div className="mt-8 flex items-center justify-center gap-2 py-10 text-sm text-slate-500">
            <RefreshCw size={17} className="animate-spin" />
            Loading application settings...
          </div>
        ) : (
          <div className="mt-6 space-y-4">
            <div className="flex flex-col justify-between gap-4 rounded-lg border border-slate-200 p-5 sm:flex-row sm:items-center">
              <div>
                <div className="flex items-center gap-2">
                  <h3 className="font-semibold text-slate-900">
                    Semgrep
                  </h3>

                  <span
                    className={`rounded-full px-2 py-1 text-[10px] font-semibold ${
                      settings.semgrep_enabled
                        ? 'bg-emerald-50 text-emerald-700'
                        : 'bg-slate-100 text-slate-500'
                    }`}
                  >
                    {settings.semgrep_enabled ? 'Enabled' : 'Disabled'}
                  </span>
                </div>

                <p className="mt-1 text-sm text-slate-500">
                  Static Application Security Testing (SAST).
                  Detects potentially insecure code patterns.
                </p>
              </div>

              <button
                type="button"
                role="switch"
                aria-checked={settings.semgrep_enabled}
                aria-label="Enable Semgrep"
                disabled={saving}
                onClick={() =>
                  handleToggle(
                    'semgrep_enabled',
                    !settings.semgrep_enabled,
                  )
                }
                className={`relative inline-flex h-7 w-12 shrink-0 items-center rounded-full transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${
                  settings.semgrep_enabled
                    ? 'bg-blue-600'
                    : 'bg-slate-300'
                }`}
              >
                <span
                  className={`inline-block h-5 w-5 transform rounded-full bg-white shadow transition-transform ${
                    settings.semgrep_enabled
                      ? 'translate-x-6'
                      : 'translate-x-1'
                  }`}
                />
              </button>
            </div>

            <div className="flex flex-col justify-between gap-4 rounded-lg border border-slate-200 p-5 sm:flex-row sm:items-center">
              <div>
                <div className="flex items-center gap-2">
                  <h3 className="font-semibold text-slate-900">
                    Trivy
                  </h3>

                  <span
                    className={`rounded-full px-2 py-1 text-[10px] font-semibold ${
                      settings.trivy_enabled
                        ? 'bg-emerald-50 text-emerald-700'
                        : 'bg-slate-100 text-slate-500'
                    }`}
                  >
                    {settings.trivy_enabled ? 'Enabled' : 'Disabled'}
                  </span>
                </div>

                <p className="mt-1 text-sm text-slate-500">
                  Software Composition Analysis (SCA).
                  Detects known vulnerabilities in dependencies.
                </p>
              </div>

              <button
                type="button"
                role="switch"
                aria-checked={settings.trivy_enabled}
                aria-label="Enable Trivy"
                disabled={saving}
                onClick={() =>
                  handleToggle(
                    'trivy_enabled',
                    !settings.trivy_enabled,
                  )
                }
                className={`relative inline-flex h-7 w-12 shrink-0 items-center rounded-full transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${
                  settings.trivy_enabled
                    ? 'bg-blue-600'
                    : 'bg-slate-300'
                }`}
              >
                <span
                  className={`inline-block h-5 w-5 transform rounded-full bg-white shadow transition-transform ${
                    settings.trivy_enabled
                      ? 'translate-x-6'
                      : 'translate-x-1'
                  }`}
                />
              </button>
            </div>
          </div>
        )}
      </section>

      {!loading && settings && enabledCount === 0 && (
        <div className="flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800">
          <AlertTriangle size={19} className="mt-0.5 shrink-0" />
          <div>
            <p className="font-semibold">
              All security scanners are disabled
            </p>
            <p className="mt-1">
              New security scans will be rejected until at least one scanner is enabled.
            </p>
          </div>
        </div>
      )}

      {settings && (
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="text-sm font-semibold text-slate-900">
            Configuration information
          </h3>

          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <div>
              <p className="text-xs text-slate-400">
                Configuration scope
              </p>
              <p className="mt-1 text-sm font-medium text-slate-700">
                Global application settings
              </p>
            </div>

            <div>
              <p className="text-xs text-slate-400">
                Last updated
              </p>
              <p className="mt-1 text-sm font-medium text-slate-700">
                {new Date(settings.updated_at).toLocaleString()}
              </p>
            </div>
          </div>

          <p className="mt-4 border-t border-slate-100 pt-4 text-xs text-slate-400">
            Scanner configuration changes are saved to the backend and apply to subsequent scan executions.
          </p>
        </section>
      )}
    </div>
  )
}

export default Settings
