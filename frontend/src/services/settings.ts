
import apiRequest from './api'

export interface ApplicationSettings {
  id: number
  semgrep_enabled: boolean
  trivy_enabled: boolean
  updated_at: string
}

export interface ApplicationSettingsUpdate {
  semgrep_enabled?: boolean
  trivy_enabled?: boolean
}

export function getSettings(): Promise<ApplicationSettings> {
  return apiRequest<ApplicationSettings>('/settings/')
}

export function updateSettings(
  settings: ApplicationSettingsUpdate,
): Promise<ApplicationSettings> {
  return apiRequest<ApplicationSettings>('/settings/', {
    method: 'PATCH',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(settings),
  })
}
