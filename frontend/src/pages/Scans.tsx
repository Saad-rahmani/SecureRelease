
import { useEffect, useState } from 'react'
import {
  Play,
  RefreshCw,
  ScanSearch,
  Clock,
  CheckCircle2,
  XCircle,
  AlertCircle,
  GitCompareArrows,
  ShieldCheck,
  ArrowUpRight,
  Minus,
  FileCode2,
} from 'lucide-react'

import { getProjects } from '../services/projects'
import {
  getScans,
  createScan,
  executeScan,
  compareScans,
} from '../services/scans'
import { getProjectSources } from '../services/uploads'

import type {
  Project,
  Scan,
  SourceVersion,
  ScanComparison,
  ComparisonCategory,
  Finding,
} from '../types/api'

function Scans() {
  const [projects, setProjects] = useState<Project[]>([])
  const [scans, setScans] = useState<Scan[]>([])
  const [sources, setSources] = useState<SourceVersion[]>([])

  const [selectedProject, setSelectedProject] = useState('')
  const [selectedSource, setSelectedSource] = useState('')

  const [loading, setLoading] = useState(true)
  const [loadingSources, setLoadingSources] = useState(false)
  const [creating, setCreating] = useState(false)
  const [executingScanId, setExecutingScanId] = useState<number | null>(null)

  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  // Scan comparison state
  const [comparisonProject, setComparisonProject] = useState('')
  const [olderScanId, setOlderScanId] = useState('')
  const [newerScanId, setNewerScanId] = useState('')
  const [comparison, setComparison] = useState<ScanComparison | null>(null)
  const [comparisonCategory, setComparisonCategory] =
    useState<ComparisonCategory>('new')
  const [comparing, setComparing] = useState(false)
  const [comparisonError, setComparisonError] = useState('')

  async function loadData(
    showLoading = true,
    clearError = true,
  ) {
    if (showLoading) {
      setLoading(true)
    }

    if (clearError) {
      setError('')
    }

    try {
      const [projectData, scanData] = await Promise.all([
        getProjects(),
        getScans(),
      ])

      setProjects(projectData)
      setScans(scanData)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Failed to load scan data.',
      )
    } finally {
      setLoading(false)
    }
  }

  async function loadSources(projectId: string) {
    setSelectedProject(projectId)
    setSelectedSource('')
    setSources([])
    setError('')
    setSuccess('')

    if (!projectId) return

    setLoadingSources(true)

    try {
      const response = await getProjectSources(Number(projectId))
      setSources(response.sources)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Failed to load source versions.',
      )
    } finally {
      setLoadingSources(false)
    }
  }

  async function handleCreateScan() {
    if (!selectedProject || !selectedSource) {
      setError('Select a project and source version first.')
      return
    }

    setCreating(true)
    setError('')
    setSuccess('')

    try {
      const newScan = await createScan({
        project_id: Number(selectedProject),
        source_version_id: Number(selectedSource),
      })

      setSuccess(
        `Scan #${newScan.id} created successfully. Status: ${newScan.status}.`,
      )

      setSelectedSource('')
      await loadData(false, false)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Failed to create scan.',
      )
    } finally {
      setCreating(false)
    }
  }

  async function handleExecuteScan(scanId: number) {
    if (executingScanId !== null) return

    setExecutingScanId(scanId)
    setError('')
    setSuccess('')

    try {
      const completedScan = await executeScan(scanId)

      await loadData(false, false)

      setSuccess(
        `Scan #${scanId} execution finished. Status: ${completedScan.status}.`,
      )
    } catch (err) {
      await loadData(false, false)

      setError(
        err instanceof Error
          ? `Scan #${scanId} execution failed: ${err.message}`
          : `Scan #${scanId} execution failed.`,
      )
    } finally {
      setExecutingScanId(null)
    }
  }

  // Only completed scans from the selected project can be compared.
  const comparisonScans = scans
    .filter(
      (scan) =>
        scan.project_id === Number(comparisonProject) &&
        scan.status.toLowerCase() === 'completed',
    )
    .sort(
      (a, b) =>
        new Date(a.created_at).getTime() -
        new Date(b.created_at).getTime(),
    )

  const olderScanOptions = comparisonScans.filter(
    (scan) => scan.id.toString() !== newerScanId,
  )

  const newerScanOptions = comparisonScans.filter(
    (scan) =>
      scan.id.toString() !== olderScanId &&
      (!olderScanId ||
        new Date(scan.created_at).getTime() >
          new Date(
            comparisonScans.find(
              (item) => item.id.toString() === olderScanId,
            )?.created_at ?? 0,
          ).getTime()),
  )

  function handleComparisonProjectChange(projectId: string) {
    setComparisonProject(projectId)
    setOlderScanId('')
    setNewerScanId('')
    setComparison(null)
    setComparisonError('')
  }

  function handleOlderScanChange(scanId: string) {
    setOlderScanId(scanId)
    setComparison(null)
    setComparisonError('')

    if (
      scanId === newerScanId ||
      (scanId &&
        newerScanId &&
        new Date(
          comparisonScans.find(
            (scan) => scan.id.toString() === newerScanId,
          )?.created_at ?? 0,
        ).getTime() <=
          new Date(
            comparisonScans.find(
              (scan) => scan.id.toString() === scanId,
            )?.created_at ?? 0,
          ).getTime())
    ) {
      setNewerScanId('')
    }
  }

  function handleNewerScanChange(scanId: string) {
    setNewerScanId(scanId)
    setComparison(null)
    setComparisonError('')
  }

  async function handleCompareScans() {
    if (!olderScanId || !newerScanId) {
      setComparisonError('Select both scans before comparing.')
      return
    }

    if (olderScanId === newerScanId) {
      setComparisonError('Select two different scans.')
      return
    }

    setComparing(true)
    setComparisonError('')
    setComparison(null)

    try {
      const result = await compareScans(
        Number(olderScanId),
        Number(newerScanId),
      )

      setComparison(result)
      setComparisonCategory('new')
    } catch (err) {
      setComparisonError(
        err instanceof Error
          ? err.message
          : 'Failed to compare scans.',
      )
    } finally {
      setComparing(false)
    }
  }

  useEffect(() => {
    void loadData()
  }, [])

  function statusStyle(status: string) {
    switch (status.toLowerCase()) {
      case 'completed':
        return 'bg-emerald-50 text-emerald-700'
      case 'failed':
        return 'bg-red-50 text-red-700'
      case 'running':
        return 'bg-blue-50 text-blue-700'
      case 'queued':
        return 'bg-amber-50 text-amber-700'
      default:
        return 'bg-slate-100 text-slate-600'
    }
  }

  function StatusIcon({ status }: { status: string }) {
    switch (status.toLowerCase()) {
      case 'completed':
        return <CheckCircle2 size={15} />
      case 'failed':
        return <XCircle size={15} />
      case 'running':
        return <RefreshCw size={15} />
      case 'queued':
        return <Clock size={15} />
      default:
        return <AlertCircle size={15} />
    }
  }

  function severityStyle(severity: string | null) {
    switch (severity?.toUpperCase()) {
      case 'CRITICAL':
        return 'bg-red-100 text-red-700'
      case 'HIGH':
        return 'bg-orange-100 text-orange-700'
      case 'MEDIUM':
        return 'bg-amber-100 text-amber-700'
      case 'LOW':
        return 'bg-blue-100 text-blue-700'
      default:
        return 'bg-slate-100 text-slate-600'
    }
  }

  function getComparisonFindings(): Finding[] {
    if (!comparison) return []

    return comparison[comparisonCategory]
  }

  const comparisonTabs = [
    {
      key: 'new' as const,
      label: 'New',
      count: comparison?.new_count ?? 0,
      icon: ArrowUpRight,
      color: 'text-red-600',
      background: 'bg-red-50',
      description: 'Findings detected in the newer scan.',
    },
    {
      key: 'fixed' as const,
      label: 'Fixed',
      count: comparison?.fixed_count ?? 0,
      icon: ShieldCheck,
      color: 'text-emerald-600',
      background: 'bg-emerald-50',
      description: 'Findings present in the older scan but absent from the newer scan.',
    },
    {
      key: 'persistent' as const,
      label: 'Persistent',
      count: comparison?.persistent_count ?? 0,
      icon: Minus,
      color: 'text-amber-600',
      background: 'bg-amber-50',
      description: 'Findings matched across both scans.',
    },
  ]

  const activeTab = comparisonTabs.find(
    (tab) => tab.key === comparisonCategory,
  )

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Security Scans
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Create, execute, compare and manage security scans for your source code.
          </p>
        </div>

        <button
          type="button"
          onClick={() => void loadData()}
          disabled={loading || executingScanId !== null}
          className="flex items-center justify-center gap-2 rounded-lg border border-slate-200 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
        >
          <RefreshCw size={16} />
          Refresh
        </button>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {success && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">
          {success}
        </div>
      )}

      {/* Create Scan */}
      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-blue-50 text-blue-600">
            <ScanSearch size={21} />
          </div>

          <div>
            <h2 className="font-semibold text-slate-900">
              Create a new scan
            </h2>
            <p className="text-sm text-slate-500">
              Choose a project and an uploaded source version.
            </p>
          </div>
        </div>

        <div className="mt-6 grid gap-5 md:grid-cols-2">
          <div>
            <label className="mb-2 block text-sm font-medium text-slate-700">
              Select project
            </label>

            <select
              value={selectedProject}
              onChange={(event) => void loadSources(event.target.value)}
              className="h-11 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
            >
              <option value="">Choose a project</option>

              {projects.map((project) => (
                <option key={project.id} value={project.id}>
                  {project.name} (#{project.id})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium text-slate-700">
              Select source version
            </label>

            <select
              value={selectedSource}
              onChange={(event) => setSelectedSource(event.target.value)}
              disabled={
                !selectedProject ||
                loadingSources ||
                sources.length === 0
              }
              className="h-11 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100 disabled:bg-slate-100"
            >
              <option value="">
                {loadingSources
                  ? 'Loading source versions...'
                  : !selectedProject
                    ? 'Select a project first'
                    : sources.length === 0
                      ? 'No uploaded source versions'
                      : 'Choose a source version'}
              </option>

              {sources.map((source) => (
                <option
                  key={source.source_version_id}
                  value={source.source_version_id}
                >
                  Version {source.version} — ID {source.source_version_id}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="mt-6 flex justify-end">
          <button
            type="button"
            onClick={() => void handleCreateScan()}
            disabled={!selectedProject || !selectedSource || creating}
            className="flex items-center gap-2 rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Play size={16} />
            {creating ? 'Creating scan...' : 'Create Scan'}
          </button>
        </div>
      </section>

      {/* Scan Comparison */}
      <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b border-slate-200 px-6 py-5">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600">
              <GitCompareArrows size={21} />
            </div>

            <div>
              <h2 className="font-semibold text-slate-900">
                Scan Comparison
              </h2>
              <p className="mt-1 text-sm text-slate-500">
                Compare two completed scans to identify security changes.
              </p>
            </div>
          </div>
        </div>

        <div className="p-6">
          <div className="grid gap-5 md:grid-cols-3">
            <div>
              <label className="mb-2 block text-sm font-medium text-slate-700">
                Project
              </label>

              <select
                value={comparisonProject}
                onChange={(event) =>
                  handleComparisonProjectChange(event.target.value)
                }
                className="h-11 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
              >
                <option value="">Choose a project</option>

                {projects.map((project) => (
                  <option key={project.id} value={project.id}>
                    {project.name} (#{project.id})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-2 block text-sm font-medium text-slate-700">
                Older scan
              </label>

              <select
                value={olderScanId}
                onChange={(event) =>
                  handleOlderScanChange(event.target.value)
                }
                disabled={!comparisonProject || comparisonScans.length < 2}
                className="h-11 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100 disabled:bg-slate-100"
              >
                <option value="">Select older scan</option>

                {olderScanOptions.map((scan) => (
                  <option key={scan.id} value={scan.id}>
                    Scan #{scan.id} — {new Date(scan.created_at).toLocaleString()}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-2 block text-sm font-medium text-slate-700">
                Newer scan
              </label>

              <select
                value={newerScanId}
                onChange={(event) =>
                  handleNewerScanChange(event.target.value)
                }
                disabled={!olderScanId || newerScanOptions.length === 0}
                className="h-11 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100 disabled:bg-slate-100"
              >
                <option value="">Select newer scan</option>

                {newerScanOptions.map((scan) => (
                  <option key={scan.id} value={scan.id}>
                    Scan #{scan.id} — {new Date(scan.created_at).toLocaleString()}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="mt-5 flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
            <p className="text-xs text-slate-500">
              Only completed scans from the selected project are available.
            </p>

            <button
              type="button"
              onClick={() => void handleCompareScans()}
              disabled={
                !olderScanId ||
                !newerScanId ||
                comparing
              }
              className="inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {comparing ? (
                <RefreshCw size={16} className="animate-spin" />
              ) : (
                <GitCompareArrows size={16} />
              )}
              {comparing ? 'Comparing scans...' : 'Compare Scans'}
            </button>
          </div>

          {comparisonProject && comparisonScans.length < 2 && (
            <div className="mt-4 rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800">
              This project needs at least two completed scans before comparison is possible.
            </div>
          )}

          {comparisonError && (
            <div className="mt-4 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
              {comparisonError}
            </div>
          )}
        </div>

        {comparison && (
          <div className="border-t border-slate-200 bg-slate-50/70 p-6">
            <div className="mb-5 flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
              <div>
                <h3 className="font-semibold text-slate-900">
                  Comparison Results
                </h3>
                <p className="mt-1 text-xs text-slate-500">
                  Scan #{comparison.older_scan_id} compared with Scan #{comparison.newer_scan_id}
                </p>
              </div>

              <span className="text-xs text-slate-500">
                Project #{comparison.project_id}
              </span>
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              {comparisonTabs.map((tab) => {
                const Icon = tab.icon
                const isActive = comparisonCategory === tab.key

                return (
                  <button
                    key={tab.key}
                    type="button"
                    onClick={() => setComparisonCategory(tab.key)}
                    className={`rounded-xl border p-4 text-left transition ${
                      isActive
                        ? 'border-indigo-300 bg-white shadow-sm ring-1 ring-indigo-100'
                        : 'border-slate-200 bg-white hover:border-slate-300'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-medium text-slate-600">
                        {tab.label}
                      </span>

                      <span className={`flex h-9 w-9 items-center justify-center rounded-lg ${tab.background} ${tab.color}`}>
                        <Icon size={19} />
                      </span>
                    </div>

                    <p className="mt-3 text-3xl font-bold text-slate-900">
                      {tab.count}
                    </p>

                    <p className="mt-1 text-xs text-slate-500">
                      {tab.description}
                    </p>
                  </button>
                )
              })}
            </div>

            <div className="mt-6 overflow-hidden rounded-xl border border-slate-200 bg-white">
              <div className="border-b border-slate-200 px-5 py-4">
                <div className="flex items-center justify-between gap-3">
                  <div>
                    <h4 className="font-semibold text-slate-900">
                      {activeTab?.label} Findings
                    </h4>
                    <p className="mt-1 text-xs text-slate-500">
                      {getComparisonFindings().length} findings in this category
                    </p>
                  </div>

                  <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-600">
                    {activeTab?.label}
                  </span>
                </div>
              </div>

              {getComparisonFindings().length === 0 ? (
                <div className="px-5 py-12 text-center">
                  <ShieldCheck size={32} className="mx-auto text-emerald-500" />
                  <p className="mt-3 font-medium text-slate-800">
                    No {comparisonCategory} findings
                  </p>
                  <p className="mt-1 text-sm text-slate-500">
                    There are no findings in this comparison category.
                  </p>
                </div>
              ) : (
                <div className="divide-y divide-slate-100">
                  {getComparisonFindings().map((finding) => (
                    <div
                      key={finding.id}
                      className="p-5 transition hover:bg-slate-50"
                    >
                      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
                        <div className="min-w-0">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${severityStyle(finding.severity)}`}>
                              {finding.severity ?? 'Unclassified'}
                            </span>

                            <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-600">
                              {finding.scanner}
                            </span>

                            <span className="text-xs text-slate-400">
                              Finding #{finding.id}
                            </span>
                          </div>

                          <h5 className="mt-3 font-semibold text-slate-900">
                            {finding.title}
                          </h5>

                          <p className="mt-1 break-all text-xs text-slate-500">
                            Rule: {finding.rule_id}
                          </p>
                        </div>

                        <div className="flex shrink-0 items-center gap-2 text-xs text-slate-500">
                          <FileCode2 size={15} />
                          {finding.file_path}
                          {finding.start_line !== null &&
                            finding.start_line !== undefined &&
                            `:${finding.start_line}`}
                        </div>
                      </div>

                      {finding.description && (
                        <p className="mt-3 text-sm leading-relaxed text-slate-600">
                          {finding.description}
                        </p>
                      )}

                      {finding.package_name && (
                        <div className="mt-3 flex flex-wrap gap-4 text-xs text-slate-500">
                          <span>
                            Package: <strong className="text-slate-700">{finding.package_name}</strong>
                          </span>

                          {finding.installed_version && (
                            <span>
                              Installed: <strong className="text-slate-700">{finding.installed_version}</strong>
                            </span>
                          )}

                          {finding.fixed_version && (
                            <span>
                              Fixed version: <strong className="text-emerald-700">{finding.fixed_version}</strong>
                            </span>
                          )}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>

            <p className="mt-4 text-xs leading-relaxed text-slate-500">
              Comparison classifications are based on scanner-specific finding identities. A matched finding is classified as persistent; this does not independently establish exploitability or remediation effectiveness.
            </p>
          </div>
        )}
      </section>

      {/* Scan History */}
      <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b border-slate-200 px-6 py-5">
          <h2 className="font-semibold text-slate-900">
            Scan History
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Execute queued scans and review previous scan results.
          </p>
        </div>

        {loading ? (
          <div className="p-10 text-center text-sm text-slate-500">
            Loading scans...
          </div>
        ) : scans.length === 0 ? (
          <div className="p-10 text-center">
            <ScanSearch size={30} className="mx-auto text-slate-300" />
            <p className="mt-3 font-medium text-slate-700">
              No scans yet
            </p>
            <p className="mt-1 text-sm text-slate-500">
              Create your first scan using the form above.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[900px] text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-6 py-4 font-semibold">Scan ID</th>
                  <th className="px-6 py-4 font-semibold">Project ID</th>
                  <th className="px-6 py-4 font-semibold">Source Version</th>
                  <th className="px-6 py-4 font-semibold">Status</th>
                  <th className="px-6 py-4 font-semibold">Created</th>
                  <th className="px-6 py-4 font-semibold">Action</th>
                </tr>
              </thead>

              <tbody className="divide-y divide-slate-100">
                {scans.map((scan) => {
                  const isExecuting = executingScanId === scan.id
                  const isQueued = scan.status.toLowerCase() === 'queued'

                  return (
                    <tr key={scan.id} className="hover:bg-slate-50">
                      <td className="px-6 py-4 font-semibold text-slate-800">
                        #{scan.id}
                      </td>

                      <td className="px-6 py-4 text-slate-600">
                        #{scan.project_id}
                      </td>

                      <td className="px-6 py-4 text-slate-600">
                        {scan.source_version_id
                          ? `#${scan.source_version_id}`
                          : '—'}
                      </td>

                      <td className="px-6 py-4">
                        <span
                          className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ${statusStyle(scan.status)}`}
                        >
                          <StatusIcon status={scan.status} />
                          {scan.status}
                        </span>
                      </td>

                      <td className="px-6 py-4 text-slate-500">
                        {new Date(scan.created_at).toLocaleString()}
                      </td>

                      <td className="px-6 py-4">
                        {isExecuting ? (
                          <span className="inline-flex items-center gap-2 text-xs font-medium text-blue-600">
                            <RefreshCw size={14} className="animate-spin" />
                            Executing...
                          </span>
                        ) : isQueued ? (
                          <button
                            type="button"
                            onClick={() => void handleExecuteScan(scan.id)}
                            disabled={executingScanId !== null}
                            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-3 py-2 text-xs font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
                          >
                            <Play size={13} />
                            Execute
                          </button>
                        ) : (
                          <span className="text-xs text-slate-400">
                            —
                          </span>
                        )}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <p className="text-xs text-slate-500">
        Scan execution currently runs synchronously. It may take some time
        while Semgrep and Trivy analyse the uploaded source code.
      </p>
    </div>
  )
}

export default Scans
