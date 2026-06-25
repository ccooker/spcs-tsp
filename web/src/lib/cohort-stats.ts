import type { StudentListItem } from "./api"

export type HealthBand = "green" | "amber" | "red"

export interface CohortStats {
  total: number
  completePct: number
  missingDocs: number
}

export function computeCohortStats(students: StudentListItem[]): CohortStats {
  const total = students.length
  const complete = students.filter((student) => student.status === "Complete").length
  const completePct = total === 0 ? 0 : Math.round((complete / total) * 100)
  const missingDocs = students.reduce((sum, student) => {
    const present = Number.parseInt(student.score.split("/")[0] ?? "0", 10)
    return sum + (6 - present)
  }, 0)

  return { total, completePct, missingDocs }
}

export function getHealthBand(completePct: number): HealthBand {
  if (completePct >= 90) {
    return "green"
  }
  if (completePct >= 70) {
    return "amber"
  }
  return "red"
}

export function getMissingDocsHealthBand(completePct: number): HealthBand {
  return getHealthBand(completePct)
}
