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

  // Load dashboard data from the backend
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

  // Manually refresh dashboard data
  function handleRefresh() {
    if (refreshing || loading) return

    setRefreshing(true)
    setRefreshKey((previous) => previous + 1)
  }

  const { projects, scans, findings } = dashboard

  // Dashboard metrics
  const completedScans = scans.filter(
    (scan) => scan.status.toLowerCase() === 'completed',
  ).length

  const criticalFindings = findings.filter(
    (finding) => finding.severity?.toUpperCase() === 'CRITICAL',
  ).length

  // Vulnerability severity distribution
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

  // Scanner distribution
  const scannerCounts = Object.entries(
    findings.reduce<Record<string, number>>((counts, finding) => {
      const scanner = finding.scanner.trim().toLowerCase() || 'unknown'
      counts[scanner] = (counts[scanner] ?? 0) + 1
      return counts
    }, {}),
  )
    .map(([scanner, count]) => ({
      name:
        scanner === 'unknown'
          ? 'Unknown'
          : scanner.charAt(0).toUpperCase() + scanner.slice(1),
      count,
      percentage:
        findings.length > 0 ? (count / findings.length) * 100 : 0,
      color:
        scanner === 'semgrep'
          ? 'bg-blue-600'
          : scanner === 'trivy'
            ? 'bg-emerald-500'
            : 'bg-slate-500',
    }))
    .sort((a, b) => b.count - a.count)

  // Recent scans
  const recentScans = scans.slice(0, 3)

  const projectMap = new Map(
    projects.map((project) => [project.id, project.name]),
  )

  const getScanFindings = (scanId: number) =>
    findings.filter((finding) => finding.scan_id === scanId)

  // Project security status based on the latest scan
  const projectSecurityStatuses = projects
    .map((project) => {
      const projectScans = scans
        .filter((scan) => scan.project_id === project.id)
        .sort((a, b) => {
          const dateDifference =
            new Date(b.created_at).getTime() -
            new Date(a.created_at).getTime()

          return dateDifference || b.id - a.id
        })

      const latestScan = projectScans[0]

      // Project has never been scanned
      if (!latestScan) {
        return {
          project,
          scan: null,
          status: 'Not Scanned',
          description: 'No security scans recorded',
          findingCount: 0,
          badgeStyle: 'bg-slate-100 text-slate-600',
        }
      }

      const scanStatus = latestScan.status.toLowerCase()

      // Scan is still queued or running
      if (scanStatus === 'queued' || scanStatus === 'running') {
        return {
          project,
          scan: latestScan,
          status: 'Scan Pending',
          description: 'Latest scan is not yet complete',
          findingCount: 0,
          badgeStyle: 'bg-blue-50 text-blue-700',
        }
      }

      // Latest scan failed
      if (scanStatus === 'failed') {
        return {
          project,
          scan: latestScan,
          status: 'Scan Failed',
          description: 'Latest security scan failed',
          findingCount: 0,
          badgeStyle: 'bg-red-50 text-red-700',
        }
      }

      // Handle unexpected scan status
      if (scanStatus !== 'completed') {
        return {
          project,
          scan: latestScan,
          status: 'Scan Pending',
          description: 'Latest scan status is unknown',
          findingCount: 0,
          badgeStyle: 'bg-amber-50 text-amber-700',
        }
      }

      // Only findings from the latest completed scan are considered
      const latestFindings = getScanFindings(latestScan.id)

      const hasCritical = latestFindings.some(
        (finding) => finding.severity?.toUpperCase() === 'CRITICAL',
      )

      const hasHigh = latestFindings.some(
        (finding) => finding.severity?.toUpperCase() === 'HIGH',
      )

      // Critical risk
      if (hasCritical) {
        return {
          project,
          scan: latestScan,
          status: 'Critical Risk',
          description: 'Critical vulnerabilities detected',
          findingCount: latestFindings.length,
          badgeStyle: 'bg-red-50 text-red-700',
        }
      }

      // High risk
      if (hasHigh) {
        return {
          project,
          scan: latestScan,
          status: 'High Risk',
          description: 'High-severity vulnerabilities detected',
          findingCount: latestFindings.length,
          badgeStyle: 'bg-orange-50 text-orange-700',
        }
      }

      // Medium, low or unclassified findings
      if (latestFindings.length > 0) {
        return {
          project,
          scan: latestScan,
          status: 'Findings Detected',
          description: 'Review detected security findings',
          findingCount: latestFindings.length,
          badgeStyle: 'bg-amber-50 text-amber-700',
        }
      }

      // Completed scan with no findings
      return {
        project,
        scan: latestScan,
        status: 'No Findings',
        description: 'No findings in the latest completed scan',
        findingCount: 0,
        badgeStyle: 'bg-emerald-50 text-emerald-700',
      }
    })
    .sort((a, b) => a.project.name.localeCompare(b.project.name))

  // Scanner label for recent activity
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

          {/* Severity and recent activity */}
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

          {/* Scanner Distribution */}
          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex flex-col justify-between gap-1 sm:flex-row sm:items-center">
              <div>
                <h3 className="font-semibold text-slate-900">
                  Scanner Distribution
                </h3>
                <p className="mt-1 text-xs text-slate-500">
                  Findings grouped by the scanner that detected them
                </p>
              </div>

              <span className="text-xs font-medium text-slate-400">
                {findings.length} total findings
              </span>
            </div>

            {scannerCounts.length === 0 ? (
              <div className="py-8 text-center">
                <p className="text-sm font-medium text-slate-600">
                  No scanner findings yet
                </p>
                <p className="mt-1 text-xs text-slate-400">
                  Scanner results will appear here after a scan is completed.
                </p>
              </div>
            ) : (
              <div className="mt-6 space-y-5">
                {scannerCounts.map((item) => (
                  <div key={item.name}>
                    <div className="mb-2 flex items-center justify-between gap-3">
                      <span className="text-sm font-medium text-slate-700">
                        {item.name}
                      </span>

                      <span className="text-sm font-semibold tabular-nums text-slate-800">
                        {item.count}{' '}
                        <span className="font-normal text-slate-400">
                          ({item.percentage.toFixed(1)}%)
                        </span>
                      </span>
                    </div>

                    <div
                      className="h-2.5 overflow-hidden rounded-full bg-slate-100"
                      role="progressbar"
                      aria-label={`${item.name} findings`}
                      aria-valuemin={0}
                      aria-valuemax={findings.length}
                      aria-valuenow={item.count}
                    >
                      <div
                        className={`h-full rounded-full transition-all ${item.color}`}
                        style={{ width: `${item.percentage}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Project Security Status */}
          <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
            <div className="border-b border-slate-200 px-5 py-5">
              <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
                <div>
                  <h3 className="font-semibold text-slate-900">
                    Project Security Status
                  </h3>
                  <p className="mt-1 text-xs text-slate-500">
                    Security posture based on each project's latest scan
                  </p>
                </div>

                <span className="text-xs font-medium text-slate-400">
                  {projects.length} registered projects
                </span>
              </div>
            </div>

            {projectSecurityStatuses.length === 0 ? (
              <div className="py-10 text-center">
                <FolderKanban
                  size={30}
                  className="mx-auto text-slate-300"
                />
                <p className="mt-3 text-sm font-medium text-slate-600">
                  No projects registered
                </p>
                <p className="mt-1 text-xs text-slate-400">
                  Register a project to view its security status.
                </p>
              </div>
            ) : (
              <div className="divide-y divide-slate-100">
                {projectSecurityStatuses.map((item) => (
                  <div
                    key={item.project.id}
                    className="flex flex-col justify-between gap-3 px-5 py-4 sm:flex-row sm:items-center"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-sm font-semibold text-slate-800">
                        {item.project.name}
                      </p>

                      <p className="mt-1 text-xs text-slate-500">
                        Project #{item.project.id}
                        {' · '}
                        {item.scan
                          ? `Latest scan #${item.scan.id}`
                          : 'No scans recorded'}
                      </p>

                      <p className="mt-1 text-xs text-slate-400">
                        {item.description}
                      </p>
                    </div>

                    <div className="flex shrink-0 items-center gap-4">
                      <span className="text-xs text-slate-500">
                        {item.scan
                          ? `${item.findingCount} ${
                              item.findingCount === 1
                                ? 'finding'
                                : 'findings'
                            }`
                          : '—'}
                      </span>

                      <span
                        className={`rounded-full px-3 py-1.5 text-xs font-semibold ${item.badgeStyle}`}
                      >
                        {item.status}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </div>
  )
}
export default Overview