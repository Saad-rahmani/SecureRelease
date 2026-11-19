
import apiRequest from './api'
import type { Project } from '../types/api'

export interface CreateProjectData {
  name: string
  description?: string | null
  repository_url?: string | null
}

export interface UpdateProjectData {
  name?: string
  description?: string | null
  repository_url?: string | null
}

export function getProjects(): Promise<Project[]> {
  return apiRequest<Project[]>('/projects/')
}

export function getProject(projectId: number): Promise<Project> {
  return apiRequest<Project>(`/projects/${projectId}`)
}

export function createProject(
  projectData: CreateProjectData,
): Promise<Project> {
  return apiRequest<Project>('/projects/', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(projectData),
  })
}

export function updateProject(
  projectId: number,
  projectData: UpdateProjectData,
): Promise<Project> {
  return apiRequest<Project>(`/projects/${projectId}`, {
    method: 'PATCH',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(projectData),
  })
}

export function deleteProject(projectId: number): Promise<void> {
  return apiRequest<void>(`/projects/${projectId}`, {
    method: 'DELETE',
  })
}
