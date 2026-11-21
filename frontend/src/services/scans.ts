
import apiRequest from './api'
import type { Scan, ScanComparison } from '../types/api'

export interface CreateScanData {
  project_id: number
  source_version_id: number
}

export function getScans(): Promise<Scan[]> {
  return apiRequest<Scan[]>('/scans/')
}

export function getScan(scanId: number): Promise<Scan> {
  return apiRequest<Scan>(`/scans/${scanId}`)
}

export function createScan(
  scanData: CreateScanData,
): Promise<Scan> {
  return apiRequest<Scan>('/scans/', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(scanData),
  })
}

export function executeScan(scanId: number): Promise<Scan> {
  return apiRequest<Scan>(`/scans/${scanId}/execute`, {
    method: 'POST',
  })
}

export function compareScans(
  olderScanId: number,
  newerScanId: number,
): Promise<ScanComparison> {
  return apiRequest<ScanComparison>(
    `/scans/compare/${olderScanId}/${newerScanId}`,
  )
}
