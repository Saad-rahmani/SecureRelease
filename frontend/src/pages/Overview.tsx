
import { useEffect, useState } from 'react'

import {
  FolderKanban,
  ScanSearch,
  Bug,
  ShieldAlert,
  ArrowUpRight,
  RefreshCw,
} from 'lucide-react'

import MetricCard from '../components/dashboard/MetricCard'

import { getProjects } from '../services/projects'
import { getScans } from '../services/scans'
import { getFindings } from '../services/findings'

import type { Project, Scan, Finding } from '../types/api'

interface DashboardData {
  projects: Project[]
  scans: Scan[]
  findings: Finding[]
}

const severityConfig = [
  { label: 'Critical', color: 'bg-red-500' },
  { label: 'High', color: 'bg-orange-500' },
  { label: 'Medium', color: 'bg-amber-400' },
  { label: 'Low', color: 'bg-blue-500' },
]

function formatRelativeTime(dateString: string): string {
  const date = new Date(dateString)

  if (Number.isNaN(date.getTime())) {
    return 'Date unavailable'
  }

  const difference = Date.now() - date.getTime()
  const minutes = Math.floor(difference / 60000)

  if (minutes < 1) return 'Just now'
  if (minutes < 60) return `${minutes} minute${minutes === 1 ? '' : 's'} ago`

  const hours = Math.floor(minutes / 60)

  if (hours < 24) return `${hours} hour${hours === 1 ? '' : 's'} ago`

  const days = Math.floor(hours / 24)

  if (days < 30) return `${days} day${days === 1 ? '' : 's'} ago`

  return date.toLocaleDateString()
}

function Overview() {
  const [dashboard, setDashboard] = useState<DashboardData>({
    projects: [],
    scans: [],
    findings: [],
  })

  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [refreshKey, setRefreshKey] = useState(0)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false

    async function loadDashboard() {
      try {
        setError(null)

        const [projects, scans, findings] = await Promise.all([
          getProjects(),
          getScans(),
          getFindings(),
        ])

        if (!cancelled) {
          setDashboard({
            projects,
            scans,
            findings,
          })
        }
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : 'Unable to load dashboard data.',
          )
        }
      } finally {
        if (!cancelled) {
          setLoading(false)
          setRefreshing(false)
        }
      }
    }

    loadDashboard()

    return () => {
      cancelled = true
    }
  }, [refreshKey])

  function handleRefresh() {
    if (refreshing || loading) return

    setRefreshing(true)
    setRefreshKey((previous) => previous + 1)
  }

  const { projects, scans, findings } = dashboard

  const completedScans = scans.filter(
    (scan) => scan.status.toLowerCase() === 'completed',
  ).length

  const criticalFindings = findings.filter(
    (finding) => finding.severity?.toUpperCase() === 'CRITICAL',
  ).length

  const severityCounts = severityConfig.map((severity) => ({
    ...severity,
    count: findings.filter(
      (finding) =>
        finding.severity?.toUpperCase() === severity.label.toUpperCase(),
    ).length,
  }))

  const maxSeverityCount = Math.max(
    ...severityCounts.map((item) => item.count),
    1,
  )

  const recentScans = scans.slice(0, 3)

  const projectMap = new Map(
    projects.map((project) => [project.id, project.name]),
  )

  const getScanFindings = (scanId: number) =>
    findings.filter((finding) => finding.scan_id === scanId)

  const getScannerLabel = (scanFindings: Finding[]) => {
    const scanners = [
      ...new Set(scanFindings.map((finding) => finding.scanner.toLowerCase())),
    ]

    if (scanners.length === 0) return 'No scanner findings'

    return scanners
      .map((scanner) => scanner.charAt(0).toUpperCase() + scanner.slice(1))
      .join(' + ')
  }

  return (
    <div className="space-y-7">

      {/* Page introduction */}
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-2xl font-bold tracking-tight text-slate-900">
            Security Overview
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Monitor your projects, security scans and vulnerabilities.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={handleRefresh}
            disabled={loading || refreshing}
            className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-200 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60"
          >
            <RefreshCw
              size={16}
              className={refreshing ? 'animate-spin' : ''}
            />
            {refreshing ? 'Refreshing...' : 'Refresh'}
          </button>

          <button
            type="button"
            onClick={() => {
              window.dispatchEvent(
                new CustomEvent('securerelease:navigate-scans'),
              )
            }}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-blue-700"
          >
            <ScanSearch size={17} />
            New Scan
          </button>
        </div>
      </div>

      {/* Loading state */}
      {loading && (
        <div className="rounded-xl border border-slate-200 bg-white p-6 text-center text-sm text-slate-500">
          Loading security overview...
        </div>
      )}

      {/* Error state */}
      {!loading && error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-5">
          <p className="font-semibold text-red-700">
            Unable to load dashboard
          </p>
          <p className="mt-1 text-sm text-red-600">{error}</p>
          <button
            type="button"
            onClick={handleRefresh}
            disabled={refreshing}
            className="mt-3 text-sm font-semibold text-red-700 underline disabled:opacity-60"
          >
            Try again
          </button>
        </div>
      )}

      {/* Dashboard data */}
      {!loading && !error && (
        <>
          {/* Metric cards */}
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-4">
            <MetricCard
              title="Total Projects"
              value={projects.length}
              subtitle="Registered projects"
              icon={FolderKanban}
              iconColor="text-blue-600"
              iconBackground="bg-blue-50"
            />

            <MetricCard
              title="Completed Scans"
              value={completedScans}
              subtitle={`Out of ${scans.length} total scans`}
              icon={ScanSearch}
              iconColor="text-emerald-600"
              iconBackground="bg-emerald-50"
            />

            <MetricCard
              title="Total Findings"
              value={findings.length}
              subtitle="Across all recorded scans"
              icon={Bug}
              iconColor="text-orange-600"
              iconBackground="bg-orange-50"
            />

            <MetricCard
              title="Critical Findings"
              value={criticalFindings}
              subtitle="Require immediate attention"
              icon={ShieldAlert}
              iconColor="text-red-600"
              iconBackground="bg-red-50"
            />
          </div>

          {/* Lower dashboard sections */}
          <div className="grid grid-cols-1 gap-5 xl:grid-cols-3">

            {/* Severity overview */}
            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm xl:col-span-1">
              <div className="flex items-center justify-between">
                <h3 className="font-semibold text-slate-900">
                  Vulnerability Severity
                </h3>
                <span className="text-xs text-slate-400">
                  {findings.length} total
                </span>
              </div>

              <div className="mt-6 space-y-5">
                {severityCounts.map((item) => (
                  <div key={item.label}>
                    <div className="mb-2 flex items-center justify-between text-sm">
                      <span className="font-medium text-slate-600">
                        {item.label}
                      </span>
                      <span className="font-semibold text-slate-800">
                        {item.count}
                      </span>
                    </div>

                    <div className="h-2 overflow-hidden rounded-full bg-slate-100">
                      <div
                        className={`h-full rounded-full ${item.color}`}
                        style={{
                          width: `${(item.count / maxSeverityCount) * 100}%`,
                        }}
                      />
                    </div>
                  </div>
                ))}

                {findings.some((finding) => !finding.severity) && (
                  <p className="text-xs text-slate-500">
                    Unclassified:{' '}
                    {findings.filter((finding) => !finding.severity).length}
                  </p>
                )}
              </div>
            </section>

            {/* Recent activity */}
            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm xl:col-span-2">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="font-semibold text-slate-900">
                    Recent Security Activity
                  </h3>
                  <p className="mt-1 text-xs text-slate-500">
                    Latest scan activity across your projects
                  </p>
                </div>

                <button
                  type="button"
                  onClick={() => {
                    window.dispatchEvent(
                      new CustomEvent('securerelease:navigate-scans'),
                    )
                  }}
                  className="flex items-center gap-1 text-xs font-medium text-blue-600 hover:text-blue-700"
                >
                  View all
                  <ArrowUpRight size={14} />
                </button>
              </div>

              <div className="mt-5 divide-y divide-slate-100">
                {recentScans.length === 0 ? (
                  <div className="py-10 text-center">
                    <ScanSearch className="mx-auto text-slate-300" size={28} />
                    <p className="mt-3 text-sm font-medium text-slate-600">
                      No scans yet
                    </p>
                    <p className="mt-1 text-xs text-slate-400">
                      Create a scan to see security activity here.
                    </p>
                  </div>
                ) : (
                  recentScans.map((scan) => {
                    const scanFindings = getScanFindings(scan.id)
                    const status = scan.status.toLowerCase()

                    return (
                      <div
                        key={scan.id}
                        className="flex flex-col justify-between gap-3 py-4 sm:flex-row sm:items-center"
                      >
                        <div>
                          <p className="text-sm font-semibold text-slate-800">
                            {projectMap.get(scan.project_id) ??
                              `Project #${scan.project_id}`}
                          </p>

                          <p className="mt-1 text-xs text-slate-500">
                            Scan #{scan.id} · {getScannerLabel(scanFindings)} ·{' '}
                            {formatRelativeTime(scan.created_at)}
                          </p>
                        </div>

                        <div className="flex items-center gap-4">
                          <span className="text-xs text-slate-500">
                            {scanFindings.length}{' '}
                            {scanFindings.length === 1 ? 'finding' : 'findings'}
                          </span>

                          <span
                            className={`rounded-full px-2.5 py-1 text-xs font-medium ${
                              status === 'completed'
                                ? 'bg-emerald-50 text-emerald-700'
                                : status === 'failed'
                                  ? 'bg-red-50 text-red-700'
                                  : status === 'running'
                                    ? 'bg-blue-50 text-blue-700'
                                    : 'bg-amber-50 text-amber-700'
                            }`}
                          >
                            {scan.status.charAt(0).toUpperCase() +
                              scan.status.slice(1)}
                          </span>
                        </div>
                      </div>
                    )
                  })
                )}
              </div>
            </section>
          </div>
        </>
      )}
    </div>
  )
}

export default Overview
