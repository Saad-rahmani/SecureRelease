
import { useEffect, useState } from 'react'
import {
  FileBarChart,
  FileText,
  FileDown,
  Download,
  RefreshCw,
  ShieldCheck,
  CalendarDays,
  FolderKanban,
  AlertCircle,
  CheckCircle2,
} from 'lucide-react'

import { getProjects } from '../services/projects'
import {
  downloadReport,
  getReportableScans,
  getReportMetadata,
  type ReportMetadata,
} from '../services/reports'

import type { Project, Scan } from '../types/api'

function formatDate(value: string | null): string {
  if (!value) return 'Not recorded'

  return new Date(value).toLocaleString()
}

function Reports() {
  const [projects, setProjects] = useState<Project[]>([])
  const [scans, setScans] = useState<Scan[]>([])

  const [selectedProject, setSelectedProject] = useState('')
  const [selectedScan, setSelectedScan] = useState('')

  const [metadata, setMetadata] = useState<ReportMetadata | null>(null)

  const [loadingProjects, setLoadingProjects] = useState(true)
  const [loadingScans, setLoadingScans] = useState(false)
  const [loadingMetadata, setLoadingMetadata] = useState(false)
  const [downloading, setDownloading] = useState<'html' | 'pdf' | null>(null)

  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  useEffect(() => {
    async function loadProjects() {
      try {
        setLoadingProjects(true)
        setError('')

        const result = await getProjects()
        setProjects(result)

        if (result.length > 0) {
          setSelectedProject(String(result[0].id))
        }
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : 'Unable to load projects.',
        )
      } finally {
        setLoadingProjects(false)
      }
    }

    loadProjects()
  }, [])

  useEffect(() => {
    if (!selectedProject) {
      setScans([])
      setSelectedScan('')
      setMetadata(null)
      return
    }

    async function loadScans() {
      try {
        setLoadingScans(true)
        setError('')
        setSuccess('')
        setMetadata(null)
        setSelectedScan('')

        const result = await getReportableScans(
          Number(selectedProject),
        )

        setScans(result)

        if (result.length > 0) {
          setSelectedScan(String(result[0].id))
        }
      } catch (err) {
        setScans([])
        setError(
          err instanceof Error
            ? err.message
            : 'Unable to load completed scans.',
        )
      } finally {
        setLoadingScans(false)
      }
    }

    loadScans()
  }, [selectedProject])

  useEffect(() => {
    if (!selectedScan) {
      setMetadata(null)
      return
    }

    async function loadMetadata() {
      try {
        setLoadingMetadata(true)
        setError('')
        setMetadata(null)

        const result = await getReportMetadata(
          Number(selectedScan),
        )

        setMetadata(result)
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : 'Unable to load report details.',
        )
      } finally {
        setLoadingMetadata(false)
      }
    }

    loadMetadata()
  }, [selectedScan])

  async function handleDownload(format: 'html' | 'pdf') {
    if (!selectedScan) return

    try {
      setDownloading(format)
      setError('')
      setSuccess('')

      await downloadReport(Number(selectedScan), format)

      setSuccess(
        `${format.toUpperCase()} report downloaded successfully.`,
      )
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to download the report.',
      )
    } finally {
      setDownloading(null)
    }
  }

  const selectedProjectDetails = projects.find(
    (project) => String(project.id) === selectedProject,
  )

  const selectedScanDetails = scans.find(
    (scan) => String(scan.id) === selectedScan,
  )

  return (
    <div className="space-y-7">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="flex items-center gap-2">
            <FileBarChart className="text-blue-600" size={23} />
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">
              Security Reports
            </h1>
          </div>

          <p className="mt-1 text-sm text-slate-500">
            Generate and download security assessment reports for completed scans.
          </p>
        </div>

        <div className="flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2">
          <ShieldCheck size={17} className="text-emerald-600" />
          <span className="text-xs font-semibold text-emerald-700">
            Report engine available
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

      <div className="grid gap-6 lg:grid-cols-[1.1fr_0.9fr]">
        <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-center gap-3">
            <div className="rounded-lg bg-blue-50 p-2.5">
              <FileText size={21} className="text-blue-600" />
            </div>

            <div>
              <h2 className="font-semibold text-slate-900">
                Generate a report
              </h2>
              <p className="text-xs text-slate-500">
                Choose a project and a completed scan.
              </p>
            </div>
          </div>

          <div className="mt-7 space-y-5">
            <div>
              <label
                htmlFor="report-project"
                className="mb-2 block text-sm font-medium text-slate-700"
              >
                Select project
              </label>

              <select
                id="report-project"
                value={selectedProject}
                onChange={(event) => setSelectedProject(event.target.value)}
                disabled={loadingProjects || projects.length === 0}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-3 text-sm text-slate-800 outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-100 disabled:bg-slate-100"
              >
                {loadingProjects && <option>Loading projects...</option>}

                {!loadingProjects && projects.length === 0 && (
                  <option value="">No projects available</option>
                )}

                {projects.map((project) => (
                  <option key={project.id} value={project.id}>
                    {project.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label
                htmlFor="report-scan"
                className="mb-2 block text-sm font-medium text-slate-700"
              >
                Select completed scan
              </label>

              <select
                id="report-scan"
                value={selectedScan}
                onChange={(event) => setSelectedScan(event.target.value)}
                disabled={loadingScans || scans.length === 0}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-3 text-sm text-slate-800 outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-100 disabled:bg-slate-100"
              >
                {loadingScans && <option>Loading scans...</option>}

                {!loadingScans && scans.length === 0 && (
                  <option value="">No completed scans available</option>
                )}

                {scans.map((scan) => (
                  <option key={scan.id} value={scan.id}>
                    Scan #{scan.id} — {formatDate(scan.completed_at)}
                  </option>
                ))}
              </select>

              <p className="mt-2 text-xs text-slate-400">
                Only completed scans are available for report generation.
              </p>
            </div>

            <div className="border-t border-slate-100 pt-5">
              <p className="mb-3 text-sm font-medium text-slate-700">
                Choose report format
              </p>

              <div className="grid gap-3 sm:grid-cols-2">
                <button
                  type="button"
                  onClick={() => handleDownload('html')}
                  disabled={
                    !selectedScan ||
                    loadingMetadata ||
                    downloading !== null
                  }
                  className="flex items-center justify-center gap-2 rounded-lg border border-slate-200 bg-white px-4 py-3 text-sm font-semibold text-slate-700 transition hover:border-blue-300 hover:bg-blue-50 hover:text-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {downloading === 'html' ? (
                    <RefreshCw size={17} className="animate-spin" />
                  ) : (
                    <FileText size={17} />
                  )}

                  Download HTML
                </button>

                <button
                  type="button"
                  onClick={() => handleDownload('pdf')}
                  disabled={
                    !selectedScan ||
                    loadingMetadata ||
                    downloading !== null
                  }
                  className="flex items-center justify-center gap-2 rounded-lg bg-blue-600 px-4 py-3 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {downloading === 'pdf' ? (
                    <RefreshCw size={17} className="animate-spin" />
                  ) : (
                    <FileDown size={17} />
                  )}

                  Download PDF
                </button>
              </div>
            </div>
          </div>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-center gap-3">
            <div className="rounded-lg bg-indigo-50 p-2.5">
              <FolderKanban size={21} className="text-indigo-600" />
            </div>

            <div>
              <h2 className="font-semibold text-slate-900">
                Report details
              </h2>
              <p className="text-xs text-slate-500">
                Information about the selected scan.
              </p>
            </div>
          </div>

          {loadingMetadata ? (
            <div className="mt-8 flex items-center justify-center gap-2 py-10 text-sm text-slate-500">
              <RefreshCw size={17} className="animate-spin" />
              Loading report details...
            </div>
          ) : metadata ? (
            <div className="mt-6 space-y-4">
              <div className="rounded-lg bg-slate-50 p-4">
                <p className="text-xs font-medium uppercase tracking-wide text-slate-400">
                  Selected project
                </p>

                <p className="mt-1 font-semibold text-slate-900">
                  {metadata.project_name}
                </p>

                <p className="mt-1 text-xs text-slate-500">
                  Project ID: {metadata.project_id}
                </p>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div className="rounded-lg border border-slate-200 p-3">
                  <p className="text-xs text-slate-400">Scan ID</p>
                  <p className="mt-1 text-lg font-bold text-slate-900">
                    #{metadata.scan_id}
                  </p>
                </div>

                <div className="rounded-lg border border-slate-200 p-3">
                  <p className="text-xs text-slate-400">Status</p>
                  <p className="mt-1 flex items-center gap-1.5 text-sm font-semibold text-emerald-600">
                    <CheckCircle2 size={15} />
                    {metadata.scan_status}
                  </p>
                </div>
              </div>

              <div className="space-y-3 rounded-lg border border-slate-200 p-4">
                <div className="flex items-start gap-3">
                  <CalendarDays size={17} className="mt-0.5 text-slate-400" />
                  <div>
                    <p className="text-xs text-slate-400">Scan started</p>
                    <p className="mt-1 text-sm text-slate-700">
                      {formatDate(metadata.started_at)}
                    </p>
                  </div>
                </div>

                <div className="flex items-start gap-3">
                  <CheckCircle2 size={17} className="mt-0.5 text-emerald-500" />
                  <div>
                    <p className="text-xs text-slate-400">Scan completed</p>
                    <p className="mt-1 text-sm text-slate-700">
                      {formatDate(metadata.completed_at)}
                    </p>
                  </div>
                </div>
              </div>

              <div className="rounded-lg border border-blue-100 bg-blue-50 p-3">
                <div className="flex items-center gap-2">
                  <Download size={16} className="text-blue-600" />
                  <p className="text-xs font-semibold text-blue-800">
                    Available formats
                  </p>
                </div>

                <p className="mt-1 text-xs text-blue-700">
                  HTML and PDF security assessment reports.
                </p>
              </div>
            </div>
          ) : (
            <div className="mt-8 rounded-lg border border-dashed border-slate-200 px-4 py-12 text-center">
              <FileBarChart
                size={30}
                className="mx-auto text-slate-300"
              />

              <p className="mt-3 text-sm font-medium text-slate-600">
                No report selected
              </p>

              <p className="mt-1 text-xs text-slate-400">
                Select a project and completed scan to view report details.
              </p>
            </div>
          )}
        </section>
      </div>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="rounded-lg bg-emerald-50 p-2.5">
            <ShieldCheck size={20} className="text-emerald-600" />
          </div>

          <div>
            <h3 className="text-sm font-semibold text-slate-900">
              Report contents
            </h3>

            <p className="text-xs text-slate-500">
              Reports are generated from the findings stored for the selected scan.
            </p>
          </div>
        </div>

        <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {[
            'Project and scan information',
            'Executive summary and risk assessment',
            'Severity and scanner breakdown',
            'Detailed findings and references',
          ].map((item) => (
            <div key={item} className="flex items-start gap-2 text-sm text-slate-600">
              <CheckCircle2
                size={16}
                className="mt-0.5 shrink-0 text-emerald-500"
              />
              {item}
            </div>
          ))}
        </div>
      </section>

      {selectedProjectDetails && selectedScanDetails && (
        <p className="text-xs text-slate-400">
          Currently selected: {selectedProjectDetails.name} · Scan #{selectedScanDetails.id}
        </p>
      )}
    </div>
  )
}

export default Reports
