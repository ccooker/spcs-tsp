import { describe, expect, it, vi } from "vitest"

import { fetchLatestScanRun, fetchStudentsPage } from "./api"
import {
  computeCohortStats,
  getHealthBand,
  getMissingDocsHealthBand,
} from "./cohort-stats"
import type { StudentListItem } from "./api"

const defaultDocuments = {
  picture: true,
  academic: true,
  eca: true,
  reference: true,
  testimonial: true,
  transcript: true,
}

function student(
  overrides: Partial<StudentListItem> & Pick<StudentListItem, "score" | "status">,
): StudentListItem {
  return {
    student_number: "S001",
    full_name: "Test Student",
    class_name: "10A",
    year: "2026",
    missing_types: "",
    documents: defaultDocuments,
    ...overrides,
  }
}

describe("computeCohortStats", () => {
  it("returns zeros for an empty roster", () => {
    expect(computeCohortStats([])).toEqual({
      total: 0,
      completePct: 0,
      missingDocs: 0,
    })
  })

  it("aggregates total, completePct, and missingDocs from N/6 scores", () => {
    const students: StudentListItem[] = [
      student({ student_number: "S001", score: "6/6", status: "Complete" }),
      student({ student_number: "S002", score: "6/6", status: "Complete" }),
      student({ student_number: "S003", score: "2/6", status: "Incomplete" }),
    ]

    expect(computeCohortStats(students)).toEqual({
      total: 3,
      completePct: 67,
      missingDocs: 4,
    })
  })
})

describe("getHealthBand", () => {
  it("returns green, amber, and red at 90/70 breakpoints", () => {
    expect(getHealthBand(92)).toBe("green")
    expect(getHealthBand(75)).toBe("amber")
    expect(getHealthBand(50)).toBe("red")
  })
})

describe("getMissingDocsHealthBand", () => {
  it("mirrors completePct thresholds for missing-docs coloring", () => {
    expect(getMissingDocsHealthBand(92)).toBe("green")
    expect(getMissingDocsHealthBand(75)).toBe("amber")
    expect(getMissingDocsHealthBand(50)).toBe("red")
  })
})

describe("fetchStudentsPage", () => {
  it("requests /api/v1/students with limit=200", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        items: [],
        total: 0,
        limit: 200,
        offset: 0,
      }),
    })
    vi.stubGlobal("fetch", fetchMock)

    await fetchStudentsPage(200, 0)

    expect(fetchMock).toHaveBeenCalledWith("/api/v1/students?limit=200&offset=0")

    vi.unstubAllGlobals()
  })
})

describe("fetchLatestScanRun", () => {
  it("returns null on HTTP 404 without throwing", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 404,
      }),
    )

    await expect(fetchLatestScanRun()).resolves.toBeNull()

    vi.unstubAllGlobals()
  })
})
