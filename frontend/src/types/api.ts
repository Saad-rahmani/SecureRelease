
export interface Project {
  id: number
  name: string
  description: string | null
  repository_url: string | null
  created_at: string
}

export interface Scan {
  id: number
  project_id: number
  source_version_id: number | null
  status: string
  started_at: string | null
  completed_at: string | null
  created_at: string
}

export interface Finding {
  id: number
  scan_id: number
  scanner: string
  rule_id: string
  title: string
  description: string | null
  severity: string | null
  scanner_severity: string | null
  file_path: string
  start_line: number | null
  start_column: number | null
  end_line: number | null
  end_column: number | null
  cwe: unknown[] | null
  owasp: unknown[] | null
  package_name: string | null
  package_type: string | null
  installed_version: string | null
  fixed_version: string | null
  cvss: Record<string, unknown> | null
  references: unknown[] | null
  raw_finding: Record<string, unknown>
  created_at: string
}

export interface SourceVersion {
  source_version_id: number
  version: number
  sha256: string
  storage_path: string
  uploaded_at: string
}

export interface SourceUploadResponse {
  message: string
  duplicate: boolean
  project_id: number
  source_version_id: number
  version: number
  sha256: string
  storage_path: string
  uploaded_at: string
}
export interface ScanComparison {
  project_id: number
  older_scan_id: number
  newer_scan_id: number
  new_count: number
  fixed_count: number
  persistent_count: number
  new: Finding[]
  fixed: Finding[]
  persistent: Finding[]
}

export type ComparisonCategory = 'new' | 'fixed' | 'persistent'