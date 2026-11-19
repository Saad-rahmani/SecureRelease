
import { useEffect, useState } from 'react'
import {
  Upload,
  X,
  FileArchive,
  LoaderCircle,
  RefreshCw,
  CheckCircle2,
} from 'lucide-react'

import {
  uploadProjectSource,
  getProjectSources,
} from '../../services/uploads'

import type {
  SourceVersion,
  SourceUploadResponse,
} from '../../types/api'

interface SourceUploadModalProps {
  projectId: number
  projectName: string
  onClose: () => void
}

function SourceUploadModal({
  projectId,
  projectName,
  onClose,
}: SourceUploadModalProps) {
  const [file, setFile] = useState<File | null>(null)
  const [sources, setSources] = useState<SourceVersion[]>([])
  const [loadingSources, setLoadingSources] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState<SourceUploadResponse | null>(null)

  async function loadSources() {
    try {
      setLoadingSources(true)
      const response = await getProjectSources(projectId)
      setSources(response.sources)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Could not retrieve source versions.',
      )
    } finally {
      setLoadingSources(false)
    }
  }

  useEffect(() => {
    void loadSources()
  }, [projectId])

  function handleFileChange(
    event: React.ChangeEvent<HTMLInputElement>,
  ) {
    const selectedFile = event.target.files?.[0] ?? null

    setError('')
    setResult(null)

    if (selectedFile && !selectedFile.name.toLowerCase().endsWith('.zip')) {
      setFile(null)
      setError('Please select a ZIP archive.')
      event.target.value = ''
      return
    }

    setFile(selectedFile)
  }

  async function handleUpload() {
    if (!file) {
      setError('Select a ZIP archive before uploading.')
      return
    }

    try {
      setUploading(true)
      setError('')
      setResult(null)

      const response = await uploadProjectSource(projectId, file)

      setResult(response)
      setFile(null)

      await loadSources()
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Source upload failed.',
      )
    } finally {
      setUploading(false)
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-slate-950/50 p-4"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !uploading) {
          onClose()
        }
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="source-upload-title"
        className="my-auto w-full max-w-2xl overflow-hidden rounded-2xl bg-white shadow-2xl"
      >
        {/* Header */}
        <div className="flex items-center justify-between border-b border-slate-100 px-6 py-5">
          <div>
            <h2
              id="source-upload-title"
              className="text-lg font-semibold text-slate-900"
            >
              Upload Source Code
            </h2>

            <p className="mt-1 text-sm text-slate-500">
              Project: {projectName}
            </p>
          </div>

          <button
            type="button"
            onClick={onClose}
            disabled={uploading}
            aria-label="Close upload window"
            className="rounded-lg p-2 text-slate-400 hover:bg-slate-100 disabled:opacity-50"
          >
            <X size={19} />
          </button>
        </div>

        <div className="space-y-6 p-6">

          {/* File selection */}
          <div>
            <label
              htmlFor="source-zip"
              className="mb-2 block text-sm font-medium text-slate-700"
            >
              Select ZIP Archive
            </label>

            <label
              htmlFor="source-zip"
              className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 px-5 py-8 text-center transition hover:border-blue-400 hover:bg-blue-50/40"
            >
              <FileArchive size={34} className="text-blue-600" />

              <span className="mt-3 text-sm font-semibold text-slate-800">
                {file ? file.name : 'Choose a source ZIP file'}
              </span>

              <span className="mt-1 text-xs text-slate-500">
                Select a .zip archive containing your project source code
              </span>

              <input
                id="source-zip"
                type="file"
                accept=".zip,application/zip"
                onChange={handleFileChange}
                disabled={uploading}
                className="sr-only"
              />
            </label>

            {file && (
              <p className="mt-2 text-xs text-slate-500">
                Selected file size: {(file.size / (1024 * 1024)).toFixed(2)} MB
              </p>
            )}
          </div>

          {/* Upload button */}
          <button
            type="button"
            onClick={() => void handleUpload()}
            disabled={!file || uploading}
            className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-blue-600 px-4 py-3 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {uploading ? (
              <>
                <LoaderCircle size={17} className="animate-spin" />
                Uploading and validating...
              </>
            ) : (
              <>
                <Upload size={17} />
                Upload Source
              </>
            )}
          </button>

          {/* Upload result */}
          {result && (
            <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-4">
              <div className="flex items-center gap-2 text-sm font-semibold text-emerald-700">
                <CheckCircle2 size={18} />
                {result.message}
              </div>

              <div className="mt-3 space-y-1 text-xs text-emerald-800">
                <p>Source version: v{result.version}</p>
                <p>Source version ID: {result.source_version_id}</p>
                <p>Duplicate archive: {result.duplicate ? 'Yes' : 'No'}</p>
                <p className="break-all">SHA-256: {result.sha256}</p>
              </div>
            </div>
          )}

          {/* Error */}
          {error && (
            <div
              role="alert"
              className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700"
            >
              {error}
            </div>
          )}

          {/* Source version history */}
          <div className="border-t border-slate-100 pt-5">
            <div className="mb-4 flex items-center justify-between">
              <div>
                <h3 className="font-semibold text-slate-900">
                  Source Version History
                </h3>
                <p className="mt-1 text-xs text-slate-500">
                  Previously uploaded source archives
                </p>
              </div>

              <button
                type="button"
                onClick={() => void loadSources()}
                disabled={loadingSources}
                aria-label="Refresh source history"
                className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 disabled:opacity-50"
              >
                <RefreshCw size={16} />
              </button>
            </div>

            {loadingSources ? (
              <p className="py-4 text-center text-sm text-slate-500">
                Loading source history...
              </p>
            ) : sources.length === 0 ? (
              <p className="rounded-lg bg-slate-50 py-5 text-center text-sm text-slate-500">
                No source archives uploaded yet.
              </p>
            ) : (
              <div className="max-h-48 space-y-2 overflow-y-auto">
                {sources.map((source) => (
                  <div
                    key={source.source_version_id}
                    className="flex items-center justify-between gap-3 rounded-lg border border-slate-200 p-3"
                  >
                    <div className="flex items-center gap-3">
                      <div className="rounded-lg bg-blue-50 p-2 text-blue-600">
                        <FileArchive size={19} />
                      </div>

                      <div>
                        <p className="text-sm font-semibold text-slate-800">
                          Source Version v{source.version}
                        </p>
                        <p className="mt-1 text-xs text-slate-500">
                          {new Date(source.uploaded_at).toLocaleString()}
                        </p>
                      </div>
                    </div>

                    <span className="text-xs text-slate-500">
                      ID: {source.source_version_id}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

export default SourceUploadModal
