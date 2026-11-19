
import apiRequest from './api'
import type { Finding } from '../types/api'

export function getFindings(): Promise<Finding[]> {
  return apiRequest<Finding[]>('/findings/')
}

export function getFinding(findingId: number): Promise<Finding> {
  return apiRequest<Finding>(`/findings/${findingId}`)
}

export function getFindingsByScan(
  scanId: number,
): Promise<Finding[]> {
  return apiRequest<Finding[]>(`/findings/scan/${scanId}`)
}
