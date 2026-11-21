
import apiRequest from './api'
import type { Scan } from '../types/api'

export interface ReportMetadata {
  project_id: number
  project_name: string
  scan_id: number
  scan_status: string
  source_version_id: number | null
  started_at: string | null
  completed_at: string | null
  report_format: string
}

export function getReportableScans(
  projectId: number,
): Promise<Scan[]> {
  return apiRequest<Scan[]>(
    `/reports/projects/${projectId}/scans`,
  )
}

export function getReportMetadata(
  scanId: number,
): Promise<ReportMetadata> {
  return apiRequest<ReportMetadata>(
    `/reports/scans/${scanId}`,
  )
}

export async function downloadReport(
  scanId: number,
  format: 'html' | 'pdf',
): Promise<void> {
  const response = await fetch(
    `http://127.0.0.1:8000/reports/scans/${scanId}/${format}`,
  )

  if (!response.ok) {
    let message = `Report download failed: ${response.status}`

    try {
      const errorData = await response.json()
      message = errorData.detail || message
    } catch {
      // Keep the default error message.
    }

    throw new Error(message)
  }

  const blob = await response.blob()
  const objectUrl = URL.createObjectURL(blob)

  const link = document.createElement('a')
  link.href = objectUrl
  link.download = `securerelease-scan-${scanId}.${format}`

  document.body.appendChild(link)
  link.click()
  link.remove()

  URL.revokeObjectURL(objectUrl)
}
