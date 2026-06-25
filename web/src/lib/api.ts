export interface StudentListItem {
  student_number: string
  full_name: string | null
  class_name: string | null
  year: string | null
  score: string
  status: string
  missing_types: string
}

export interface StudentListResponse {
  items: StudentListItem[]
  total: number
  limit: number
  offset: number
}

export interface ImportRunResponse {
  id: number
  started_at: string
  completed_at: string | null
  status: string | null
  source_filename: string | null
  total_rows: number | null
  success_count: number | null
  error_count: number | null
}

export interface ScanRunResponse {
  id: number
  started_at: string
  completed_at: string | null
  status: string | null
  files_scanned: number | null
  files_linked: number | null
  orphans_found: number | null
}

const STUDENTS_PAGE_LIMIT = 200

export async function fetchStudentsPage(
  limit: number,
  offset: number,
): Promise<StudentListResponse> {
  const res = await fetch(`/api/v1/students?limit=${limit}&offset=${offset}`)
  if (!res.ok) {
    throw new Error(`Roster fetch failed: ${res.status}`)
  }
  return res.json() as Promise<StudentListResponse>
}

export async function fetchAllStudents(): Promise<StudentListItem[]> {
  const limit = STUDENTS_PAGE_LIMIT
  let offset = 0
  let total = Infinity
  const items: StudentListItem[] = []

  while (offset < total) {
    const page = await fetchStudentsPage(limit, offset)
    items.push(...page.items)
    total = page.total
    offset += page.limit
  }

  return items
}

export async function fetchLatestImportRun(): Promise<ImportRunResponse | null> {
  const res = await fetch("/api/v1/import-runs/latest")
  if (res.status === 404) {
    return null
  }
  if (!res.ok) {
    throw new Error(`Import run fetch failed: ${res.status}`)
  }
  return res.json() as Promise<ImportRunResponse>
}

export async function fetchLatestScanRun(): Promise<ScanRunResponse | null> {
  const res = await fetch("/api/v1/scan-runs/latest")
  if (res.status === 404) {
    return null
  }
  if (!res.ok) {
    throw new Error(`Scan run fetch failed: ${res.status}`)
  }
  return res.json() as Promise<ScanRunResponse>
}
