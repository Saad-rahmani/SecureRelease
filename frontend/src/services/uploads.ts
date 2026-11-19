
import apiRequest from './api'
import type {
  SourceUploadResponse,
  SourceVersion,
} from '../types/api'

export interface ProjectSourcesResponse {
  project_id: number
  total: number
  sources: SourceVersion[]
}

export function uploadProjectSource(
  projectId: number,
  file: File,
): Promise<SourceUploadResponse> {
  const formData = new FormData()
  formData.append('file', file)

  return apiRequest<SourceUploadResponse>(
    `/projects/${projectId}/source`,
    {
      method: 'POST',
      body: formData,
    },
  )
}

export function getProjectSources(
  projectId: number,
): Promise<ProjectSourcesResponse> {
  return apiRequest<ProjectSourcesResponse>(
    `/projects/${projectId}/sources`,
  )
}
