
import { useEffect, useMemo, useState } from 'react'
import {
  Search,
  RefreshCw,
  ShieldAlert,
  Bug,
  Package,
  FileCode2,
  ChevronDown,
} from 'lucide-react'

import { getFindings } from '../services/findings'
import { getScans } from '../services/scans'

import type { Finding, Scan } from '../types/api'

type Severity =
  | 'CRITICAL'
  | 'HIGH'
  | 'MEDIUM'
  | 'LOW'
  | 'UNCLASSIFIED'

function getSeverity(severity: string | null): Severity {
  const value = severity?.toUpperCase()

  if (
    value === 'CRITICAL' ||
    value === 'HIGH' ||
    value === 'MEDIUM' ||
    value === 'LOW'
  ) {
    return value
  }

  return 'UNCLASSIFIED'
}

function severityStyle(severity: Severity) {
  switch (severity) {
    case 'CRITICAL':
      return 'bg-red-100 text-red-700 border-red-200'
    case 'HIGH':
      return 'bg-orange-100 text-orange-700 border-orange-200'
    case 'MEDIUM':
      return 'bg-amber-100 text-amber-700 border-amber-200'
    case 'LOW':
      return 'bg-blue-100 text-blue-700 border-blue-200'
    default:
      return 'bg-slate-100 text-slate-600 border-slate-200'
  }
}

function Findings() {
  const [findings, setFindings] = useState<Finding[]>([])
  const [scans, setScans] = useState<Scan[]>([])

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [search, setSearch] = useState('')
  const [severityFilter, setSeverityFilter] = useState('ALL')
  const [scannerFilter, setScannerFilter] = useState('ALL')
  const [selectedScan, setSelectedScan] = useState('ALL')

  async function loadData() {
    setLoading(true)
    setError('')

    try {
      const [findingData, scanData] = await Promise.all([
        getFindings(),
        getScans(),
      ])

      setFindings(findingData)
      setScans(scanData)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to load findings and scans.',
      )
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void loadData()
  }, [])

  // Apply scan selection before calculating severity totals.
  const scopedFindings = useMemo(() => {
    if (selectedScan === 'ALL') {
      return findings
    }

    return findings.filter(
      (finding) => finding.scan_id === Number(selectedScan),
    )
  }, [findings, selectedScan])

  const counts = useMemo(() => {
    return {
      total: scopedFindings.length,
      critical: scopedFindings.filter(
        (f) => getSeverity(f.severity) === 'CRITICAL',
      ).length,
      high: scopedFindings.filter(
        (f) => getSeverity(f.severity) === 'HIGH',
      ).length,
      medium: scopedFindings.filter(
        (f) => getSeverity(f.severity) === 'MEDIUM',
      ).length,
      low: scopedFindings.filter(
        (f) => getSeverity(f.severity) === 'LOW',
      ).length,
      unclassified: scopedFindings.filter(
        (f) => getSeverity(f.severity) === 'UNCLASSIFIED',
      ).length,
    }
  }, [scopedFindings])

  const filteredFindings = useMemo(() => {
    const query = search.trim().toLowerCase()

    return scopedFindings.filter((finding) => {
      const matchesSearch =
        !query ||
        [
          finding.title,
          finding.rule_id,
          finding.file_path,
          finding.package_name ?? '',
          finding.description ?? '',
          finding.scanner,
        ]
          .join(' ')
          .toLowerCase()
          .includes(query)

      const matchesSeverity =
        severityFilter === 'ALL' ||
        getSeverity(finding.severity) === severityFilter

      const matchesScanner =
        scannerFilter === 'ALL' ||
        finding.scanner.toLowerCase() === scannerFilter.toLowerCase()

      return matchesSearch && matchesSeverity && matchesScanner
    })
  }, [scopedFindings, search, severityFilter, scannerFilter])

  function clearFilters() {
    setSearch('')
    setSeverityFilter('ALL')
    setScannerFilter('ALL')
    setSelectedScan('ALL')
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Security Findings
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Review, search and prioritise detected security vulnerabilities.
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

      <div className="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-6">
        <Metric title="Total Findings" value={counts.total} color="slate" />
        <Metric title="Critical" value={counts.critical} color="red" />
        <Metric title="High" value={counts.high} color="orange" />
        <Metric title="Medium" value={counts.medium} color="amber" />
        <Metric title="Low" value={counts.low} color="blue" />
        <Metric title="Unclassified" value={counts.unclassified} color="slate" />
      </div>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="grid gap-4 lg:grid-cols-[1fr_190px_190px_210px]">
          <div className="relative">
            <Search
              size={17}
              className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
            />
            <input
              type="search"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search title, CVE, file or package..."
              className="h-11 w-full rounded-lg border border-slate-200 bg-slate-50 pl-10 pr-4 text-sm outline-none focus:border-blue-400 focus:ring-2 focus:ring-blue-100"
            />
          </div>

          <select
            value={severityFilter}
            onChange={(event) => setSeverityFilter(event.target.value)}
            className="h-11 rounded-lg border border-slate-200 bg-white px-3 text-sm outline-none focus:border-blue-400"
          >
            <option value="ALL">All severities</option>
            <option value="CRITICAL">Critical</option>
            <option value="HIGH">High</option>
            <option value="MEDIUM">Medium</option>
            <option value="LOW">Low</option>
            <option value="UNCLASSIFIED">Unclassified</option>
          </select>

          <select
            value={scannerFilter}
            onChange={(event) => setScannerFilter(event.target.value)}
            className="h-11 rounded-lg border border-slate-200 bg-white px-3 text-sm outline-none focus:border-blue-400"
          >
            <option value="ALL">All scanners</option>
            <option value="trivy">Trivy</option>
            <option value="semgrep">Semgrep</option>
          </select>

          <select
            value={selectedScan}
            onChange={(event) => setSelectedScan(event.target.value)}
            className="h-11 rounded-lg border border-slate-200 bg-white px-3 text-sm outline-none focus:border-blue-400"
          >
            <option value="ALL">All scans</option>
            {scans.map((scan) => (
              <option key={scan.id} value={scan.id}>
                Scan #{scan.id} — Project #{scan.project_id}
              </option>
            ))}
          </select>
        </div>

        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 text-xs text-slate-500">
          <span>
            Showing {filteredFindings.length} of {scopedFindings.length} findings
            {selectedScan !== 'ALL' && ` in Scan #${selectedScan}`}
          </span>

          <button
            type="button"
            onClick={clearFilters}
            className="font-medium text-blue-600 hover:text-blue-800"
          >
            Clear filters
          </button>
        </div>
      </section>

      <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="flex items-center justify-between border-b border-slate-200 px-6 py-5">
          <div>
            <h2 className="font-semibold text-slate-900">
              Detected vulnerabilities
            </h2>
            <p className="mt-1 text-sm text-slate-500">
              Findings returned by the security scanners.
            </p>
          </div>
          <ShieldAlert size={21} className="text-slate-400" />
        </div>

        {loading ? (
          <div className="p-12 text-center text-sm text-slate-500">
            Loading findings...
          </div>
        ) : filteredFindings.length === 0 ? (
          <div className="p-12 text-center">
            <Bug size={30} className="mx-auto text-slate-300" />
            <p className="mt-3 font-medium text-slate-700">
              No findings found
            </p>
            <p className="mt-1 text-sm text-slate-500">
              Try changing your search or filters.
            </p>
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {filteredFindings.map((finding) => (
              <details key={finding.id} className="group">
                <summary className="flex cursor-pointer list-none flex-col gap-3 px-6 py-5 transition hover:bg-slate-50 lg:flex-row lg:items-center">
                  <div className="min-w-0 flex-1">
                    <div className="mb-2 flex flex-wrap items-center gap-2">
                      <span
                        className={`rounded-md border px-2 py-1 text-[10px] font-bold uppercase ${severityStyle(getSeverity(finding.severity))}`}
                      >
                        {getSeverity(finding.severity)}
                      </span>

                      <span className="rounded-md bg-slate-100 px-2 py-1 text-[10px] font-semibold uppercase text-slate-600">
                        {finding.scanner}
                      </span>

                      <span className="text-xs text-slate-400">
                        Scan #{finding.scan_id} · Finding #{finding.id}
                      </span>
                    </div>

                    <h3 className="break-words text-sm font-semibold text-slate-800">
                      {finding.title}
                    </h3>

                    <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-500">
                      <span className="inline-flex items-center gap-1">
                        <FileCode2 size={13} />
                        {finding.file_path}
                        {finding.start_line ? `:${finding.start_line}` : ''}
                      </span>

                      {finding.package_name && (
                        <span className="inline-flex items-center gap-1">
                          <Package size={13} />
                          {finding.package_name}
                        </span>
                      )}
                    </div>
                  </div>

                  <ChevronDown
                    size={18}
                    className="shrink-0 text-slate-400 transition-transform group-open:rotate-180"
                  />
                </summary>

                <div className="border-t border-slate-100 bg-slate-50/70 px-6 py-5">
                  <div className="grid gap-5 lg:grid-cols-2">
                    <div>
                      <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                        Description
                      </h4>
                      <p className="mt-2 whitespace-pre-line text-sm leading-6 text-slate-700">
                        {finding.description || 'No description provided by the scanner.'}
                      </p>
                    </div>

                    <div>
                      <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                        Technical details
                      </h4>

                      <div className="mt-2 space-y-2 text-sm">
                        <Detail label="Rule ID" value={finding.rule_id} />
                        <Detail label="Scanner" value={finding.scanner} />
                        <Detail label="Scan ID" value={String(finding.scan_id)} />
                        <Detail label="File" value={finding.file_path} />
                        <Detail
                          label="Line"
                          value={finding.start_line?.toString() ?? 'Not available'}
                        />
                        <Detail
                          label="CWE"
                          value={
                            finding.cwe?.length
                              ? finding.cwe.join(', ')
                              : 'Not available'
                          }
                        />
                        <Detail
                          label="CVSS"
                          value={
                            finding.cvss
                              ? JSON.stringify(finding.cvss)
                              : 'Not available'
                          }
                        />
                      </div>

                      {finding.package_name && (
                        <div className="mt-4 rounded-lg border border-slate-200 bg-white p-4">
                          <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                            Dependency information
                          </h4>
                          <div className="mt-3 space-y-2 text-sm">
                            <Detail label="Package" value={finding.package_name} />
                            <Detail
                              label="Type"
                              value={finding.package_type ?? 'Not available'}
                            />
                            <Detail
                              label="Installed"
                              value={finding.installed_version ?? 'Not available'}
                            />
                            <Detail
                              label="Fixed version"
                              value={finding.fixed_version ?? 'No fixed version provided'}
                            />
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              </details>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}

function Metric({
  title,
  value,
  color,
}: {
  title: string
  value: number
  color: string
}) {
  const styles: Record<string, string> = {
    slate: 'bg-slate-100 text-slate-700',
    red: 'bg-red-50 text-red-600',
    orange: 'bg-orange-50 text-orange-600',
    amber: 'bg-amber-50 text-amber-600',
    blue: 'bg-blue-50 text-blue-600',
  }

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="flex items-center justify-between gap-2">
        <p className="text-xs font-medium text-slate-500">{title}</p>
        <span className={`rounded-lg p-2 ${styles[color]}`}>
          <Bug size={17} />
        </span>
      </div>
      <p className="mt-3 text-2xl font-bold tracking-tight text-slate-900">
        {value}
      </p>
    </div>
  )
}

function Detail({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex flex-wrap justify-between gap-2 border-b border-slate-100 pb-2">
      <span className="text-slate-500">{label}</span>
      <span className="break-all text-right font-medium text-slate-800">
        {value}
      </span>
    </div>
  )
}

export default Findings
