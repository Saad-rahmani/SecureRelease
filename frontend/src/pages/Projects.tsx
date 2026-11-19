
import { useEffect, useState } from 'react'
import {
  FolderKanban,
  Plus,
  RefreshCw,
  X,
  LoaderCircle,
  Upload,
} from 'lucide-react'

import {
  getProjects,
  createProject,
} from '../services/projects'

import SourceUploadModal from '../components/dashboard/SourceUploadModal'

import type { Project } from '../types/api'

function Projects() {
  const [projects, setProjects] = useState<Project[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [successMessage, setSuccessMessage] = useState('')

  const [showModal, setShowModal] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [formError, setFormError] = useState('')

  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [repositoryUrl, setRepositoryUrl] = useState('')

  const [selectedProject, setSelectedProject] = useState<Project | null>(null)

  async function loadProjects() {
    try {
      setError('')
      setLoading(true)

      const data = await getProjects()
      setProjects(data)
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Failed to load projects.',
      )
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void loadProjects()
  }, [])

  function openModal() {
    setName('')
    setDescription('')
    setRepositoryUrl('')
    setFormError('')
    setShowModal(true)
  }

  async function handleCreateProject(
    event: React.FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault()

    if (!name.trim()) {
      setFormError('Project name is required.')
      return
    }

    if (name.trim().length > 150) {
      setFormError('Project name cannot exceed 150 characters.')
      return
    }

    if (
      repositoryUrl.trim() &&
      !/^https?:\/\/.+/i.test(repositoryUrl.trim())
    ) {
      setFormError('Repository URL must start with http:// or https://.')
      return
    }

    try {
      setSubmitting(true)
      setFormError('')
      setSuccessMessage('')

      await createProject({
        name: name.trim(),
        description: description.trim() || null,
        repository_url: repositoryUrl.trim() || null,
      })

      setShowModal(false)
      setSuccessMessage('Project created successfully.')

      await loadProjects()
    } catch (err) {
      setFormError(
        err instanceof Error ? err.message : 'Failed to create project.',
      )
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <>
      <div className="space-y-7">

        {/* Page heading */}
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h2 className="text-2xl font-bold text-slate-900">
              Projects
            </h2>
            <p className="mt-1 text-sm text-slate-500">
              Manage your applications and source-code security assessments.
            </p>
          </div>

          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => void loadProjects()}
              disabled={loading}
              className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-sm font-medium text-slate-600 transition hover:bg-slate-50 disabled:opacity-50"
            >
              <RefreshCw size={16} />
              Refresh
            </button>

            <button
              type="button"
              onClick={openModal}
              className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-blue-700"
            >
              <Plus size={17} />
              New Project
            </button>
          </div>
        </div>

        {/* Success notification */}
        {successMessage && (
          <div className="flex items-center justify-between rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">
            {successMessage}
            <button
              type="button"
              onClick={() => setSuccessMessage('')}
              aria-label="Dismiss success message"
            >
              <X size={16} />
            </button>
          </div>
        )}

        {/* Projects table */}
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
            <div>
              <h3 className="font-semibold text-slate-900">
                Registered Projects
              </h3>
              <p className="mt-1 text-xs text-slate-500">
                Projects retrieved from your SecureRelease database
              </p>
            </div>

            <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-700">
              {projects.length} projects
            </span>
          </div>

          {loading ? (
            <div className="p-12 text-center text-sm text-slate-500">
              Loading projects...
            </div>
          ) : error ? (
            <div className="p-8 text-center">
              <p className="text-sm text-red-600">{error}</p>
              <button
                type="button"
                onClick={() => void loadProjects()}
                className="mt-3 text-sm font-medium text-blue-600"
              >
                Try again
              </button>
            </div>
          ) : projects.length === 0 ? (
            <div className="p-12 text-center">
              <FolderKanban
                size={35}
                className="mx-auto text-slate-300"
              />
              <p className="mt-3 font-medium text-slate-800">
                No projects registered
              </p>
              <p className="mt-1 text-sm text-slate-500">
                Create your first project to get started.
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[850px] text-left">
                <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                  <tr>
                    <th className="px-5 py-3 font-semibold">Project</th>
                    <th className="px-5 py-3 font-semibold">Repository</th>
                    <th className="px-5 py-3 font-semibold">Created</th>
                    <th className="px-5 py-3 font-semibold">Project ID</th>
                    <th className="px-5 py-3 text-right font-semibold">Action</th>
                  </tr>
                </thead>

                <tbody className="divide-y divide-slate-100">
                  {projects.map((project) => (
                    <tr key={project.id} className="hover:bg-slate-50">
                      <td className="px-5 py-4">
                        <div className="font-medium text-slate-900">
                          {project.name}
                        </div>
                        <div className="mt-1 max-w-xs truncate text-xs text-slate-500">
                          {project.description || 'No description provided'}
                        </div>
                      </td>

                      <td className="px-5 py-4 text-sm text-slate-600">
                        {project.repository_url ? (
                          <a
                            href={project.repository_url}
                            target="_blank"
                            rel="noreferrer"
                            className="text-blue-600 hover:underline"
                          >
                            Open repository
                          </a>
                        ) : (
                          <span className="text-slate-400">
                            Not provided
                          </span>
                        )}
                      </td>

                      <td className="px-5 py-4 text-sm text-slate-600">
                        {new Date(project.created_at).toLocaleDateString()}
                      </td>

                      <td className="px-5 py-4 text-sm font-medium text-slate-600">
                        #{project.id}
                      </td>

                      <td className="px-5 py-4 text-right">
                        <button
                          type="button"
                          onClick={() => setSelectedProject(project)}
                          className="inline-flex items-center gap-2 whitespace-nowrap rounded-lg border border-blue-200 bg-blue-50 px-3 py-2 text-xs font-semibold text-blue-700 transition hover:bg-blue-100"
                        >
                          <Upload size={14} />
                          Upload Source
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>

      {/* Create project modal */}
      {showModal && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-slate-950/50 p-4"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget && !submitting) {
              setShowModal(false)
            }
          }}
        >
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="create-project-title"
            className="my-auto w-full max-w-lg rounded-2xl bg-white shadow-2xl"
          >
            <div className="flex items-center justify-between border-b border-slate-100 px-6 py-5">
              <div>
                <h3
                  id="create-project-title"
                  className="text-lg font-semibold text-slate-900"
                >
                  Create New Project
                </h3>
                <p className="mt-1 text-sm text-slate-500">
                  Register an application for security assessment.
                </p>
              </div>

              <button
                type="button"
                onClick={() => setShowModal(false)}
                disabled={submitting}
                aria-label="Close modal"
                className="rounded-lg p-2 text-slate-400 hover:bg-slate-100 disabled:opacity-50"
              >
                <X size={19} />
              </button>
            </div>

            <form onSubmit={handleCreateProject} className="space-y-5 p-6">
              <div>
                <label
                  htmlFor="project-name"
                  className="mb-2 block text-sm font-medium text-slate-700"
                >
                  Project Name <span className="text-red-500">*</span>
                </label>
                <input
                  id="project-name"
                  type="text"
                  required
                  maxLength={150}
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  placeholder="e.g. Payment Gateway API"
                  disabled={submitting}
                  className="w-full rounded-lg border border-slate-200 px-3.5 py-3 text-sm outline-none transition placeholder:text-slate-400 focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                />
              </div>

              <div>
                <label
                  htmlFor="project-description"
                  className="mb-2 block text-sm font-medium text-slate-700"
                >
                  Description
                </label>
                <textarea
                  id="project-description"
                  rows={3}
                  value={description}
                  onChange={(event) => setDescription(event.target.value)}
                  placeholder="Describe the application or project..."
                  disabled={submitting}
                  className="w-full resize-y rounded-lg border border-slate-200 px-3.5 py-3 text-sm outline-none transition placeholder:text-slate-400 focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                />
              </div>

              <div>
                <label
                  htmlFor="repository-url"
                  className="mb-2 block text-sm font-medium text-slate-700"
                >
                  Repository URL
                </label>
                <input
                  id="repository-url"
                  type="url"
                  value={repositoryUrl}
                  onChange={(event) => setRepositoryUrl(event.target.value)}
                  placeholder="https://github.com/username/repository"
                  disabled={submitting}
                  className="w-full rounded-lg border border-slate-200 px-3.5 py-3 text-sm outline-none transition placeholder:text-slate-400 focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                />
                <p className="mt-1.5 text-xs text-slate-400">
                  Optional. You can also upload a ZIP archive later.
                </p>
              </div>

              {formError && (
                <div
                  role="alert"
                  className="rounded-lg border border-red-200 bg-red-50 px-3.5 py-3 text-sm text-red-700"
                >
                  {formError}
                </div>
              )}

              <div className="flex justify-end gap-3 border-t border-slate-100 pt-5">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  disabled={submitting}
                  className="rounded-lg border border-slate-200 px-4 py-2.5 text-sm font-medium text-slate-600 transition hover:bg-slate-50 disabled:opacity-50"
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  disabled={submitting || !name.trim()}
                  className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-medium text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {submitting && (
                    <LoaderCircle size={16} className="animate-spin" />
                  )}
                  {submitting ? 'Creating...' : 'Create Project'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Source upload modal */}
      {selectedProject && (
        <SourceUploadModal
          projectId={selectedProject.id}
          projectName={selectedProject.name}
          onClose={() => setSelectedProject(null)}
        />
      )}
    </>
  )
}

export default Projects
