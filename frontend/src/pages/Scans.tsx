
import { useEffect, useState } from 'react'
import {
  Play,
  RefreshCw,
  ScanSearch,
  Clock,
  CheckCircle2,
  XCircle,
  AlertCircle,
} from 'lucide-react'

import { getProjects } from '../services/projects'
import { getScans, createScan } from '../services/scans'
import { getProjectSources } from '../services/uploads'

import type { Project, Scan, SourceVersion } from '../types/api'

function Scans() {
  const [projects, setProjects] = useState<Project[]>([])
  const [scans, setScans] = useState<Scan[]>([])
  const [sources, setSources] = useState<SourceVersion[]>([])

  const [selectedProject, setSelectedProject] = useState('')
  const [selectedSource, setSelectedSource] = useState('')

  const [loading, setLoading] = useState(true)
  const [loadingSources, setLoadingSources] = useState(false)
  const [creating, setCreating] = useState(false)

  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  async function loadData() {
    setLoading(true)
    setError('')

    try {
      const [projectData, scanData] = await Promise.all([
        getProjects(),
        getScans(),
      ])

      setProjects(projectData)
      setScans(scanData)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load scan data.')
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
      setError(err instanceof Error ? err.message : 'Failed to load source versions.')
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

      setSuccess(`Scan #${newScan.id} created successfully. Status: ${newScan.status}.`)
      setSelectedSource('')

      await loadData()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create scan.')
    } finally {
      setCreating(false)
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

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Security Scans</h1>
          <p className="mt-1 text-sm text-slate-500">
            Create and manage security scans for your source code.
          </p>
        </div>

        <button
          type="button"
          onClick={() => void loadData()}
          disabled={loading}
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

      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-blue-50 text-blue-600">
            <ScanSearch size={21} />
          </div>
          <div>
            <h2 className="font-semibold text-slate-900">Create a new scan</h2>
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
              disabled={!selectedProject || loadingSources || sources.length === 0}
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

      <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b border-slate-200 px-6 py-5">
          <h2 className="font-semibold text-slate-900">Scan History</h2>
          <p className="mt-1 text-sm text-slate-500">
            Previously created security scans.
          </p>
        </div>

        {loading ? (
          <div className="p-10 text-center text-sm text-slate-500">
            Loading scans...
          </div>
        ) : scans.length === 0 ? (
          <div className="p-10 text-center">
            <ScanSearch size={30} className="mx-auto text-slate-300" />
            <p className="mt-3 font-medium text-slate-700">No scans yet</p>
            <p className="mt-1 text-sm text-slate-500">
              Create your first scan using the form above.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[750px] text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-6 py-4 font-semibold">Scan ID</th>
                  <th className="px-6 py-4 font-semibold">Project ID</th>
                  <th className="px-6 py-4 font-semibold">Source Version</th>
                  <th className="px-6 py-4 font-semibold">Status</th>
                  <th className="px-6 py-4 font-semibold">Created</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {scans.map((scan) => (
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
                      <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ${statusStyle(scan.status)}`}>
                        <StatusIcon status={scan.status} />
                        {scan.status}
                      </span>
                    </td>
                    <td className="px-6 py-4 text-slate-500">
                      {new Date(scan.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  )
}

export default Scans
