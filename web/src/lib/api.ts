import type { StudentFilters } from "./filters"
import { buildFilterQueryString } from "./filters"

export interface DocumentPresence {
  picture: boolean
  academic: boolean
  eca: boolean
  reference: boolean
  testimonial: boolean
  transcript: boolean
}

export interface StudentListItem {
  student_number: string
  full_name: string | null
  class_name: string | null
  year: string | null
  score: string
  status: string
  missing_types: string
  documents: DocumentPresence
}

export interface StudentListResponse {
  items: StudentListItem[]
  total: number
  limit: number
  offset: number
}

export interface StudentRosterMeta {
  class_names: string[]
  years: string[]
}

export interface ChecklistItem {
  document_type_name: string
  status: string
  path: string
}

export interface StudentDetailResponse {
  student_number: string
  full_name: string | null
  class_name: string | null
  year: string | null
  score: string
  checklist: ChecklistItem[]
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

export async function fetchFilteredStudentsPage(
  filters: StudentFilters,
  limit: number,
  offset: number,
): Promise<StudentListResponse> {
  const filterQs = buildFilterQueryString(filters)
  const pagination = `limit=${limit}&offset=${offset}`
  const query = filterQs ? `${filterQs}&${pagination}` : pagination
  const res = await fetch(`/api/v1/students?${query}`)
  if (!res.ok) {
    throw new Error(`Roster fetch failed: ${res.status}`)
  }
  return res.json() as Promise<StudentListResponse>
}

export async function fetchAllFilteredStudents(
  filters: StudentFilters,
): Promise<StudentListItem[]> {
  const limit = STUDENTS_PAGE_LIMIT
  let offset = 0
  let total = Infinity
  const items: StudentListItem[] = []

  while (offset < total) {
    const page = await fetchFilteredStudentsPage(filters, limit, offset)
    items.push(...page.items)
    total = page.total
    offset += page.limit
  }

  return items
}

export async function fetchRosterMeta(): Promise<StudentRosterMeta> {
  const res = await fetch("/api/v1/students/meta")
  if (!res.ok) {
    throw new Error(`Roster meta fetch failed: ${res.status}`)
  }
  return res.json() as Promise<StudentRosterMeta>
}

export class StudentNotFoundError extends Error {
  readonly studentNumber: string

  constructor(studentNumber: string) {
    super(`Student not found: ${studentNumber}`)
    this.name = "StudentNotFoundError"
    this.studentNumber = studentNumber
  }
}

export async function fetchStudentDetail(
  studentNumber: string,
): Promise<StudentDetailResponse> {
  const res = await fetch(
    `/api/v1/students/${encodeURIComponent(studentNumber)}`,
  )
  if (res.status === 404) {
    throw new StudentNotFoundError(studentNumber)
  }
  if (!res.ok) {
    throw new Error(`Student detail fetch failed: ${res.status}`)
  }
  return res.json() as Promise<StudentDetailResponse>
}

function parseContentDisposition(header: string | null): string | null {
  if (!header) {
    return null
  }
  const match = header.match(/filename="([^"]+)"/)
  return match?.[1] ?? null
}

export async function downloadCohortCsv(filters: StudentFilters): Promise<void> {
  const filterQs = buildFilterQueryString(filters)
  const url = filterQs
    ? `/api/v1/students/export.csv?${filterQs}`
    : "/api/v1/students/export.csv"
  const res = await fetch(url)
  if (!res.ok) {
    throw new Error("Export failed")
  }
  const blob = await res.blob()
  const filename =
    parseContentDisposition(res.headers.get("Content-Disposition")) ??
    `cohort-report-${new Date().toISOString().slice(0, 10)}.csv`
  const objectUrl = URL.createObjectURL(blob)
  const anchor = document.createElement("a")
  anchor.href = objectUrl
  anchor.download = filename
  anchor.click()
  URL.revokeObjectURL(objectUrl)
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
