import { describe, expect, it, vi, beforeEach, afterEach } from "vitest"

import { downloadCohortCsv, fetchFilteredStudentsPage } from "./api"

describe("fetchFilteredStudentsPage", () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it("requests /api/v1/students with q and class filter params", async () => {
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

    await fetchFilteredStudentsPage(
      { q: "smith", class_name: "10A", year: "", status: "" },
      200,
      0,
    )

    const url = fetchMock.mock.calls[0][0] as string
    expect(url).toMatch(/^\/api\/v1\/students\?/)
    expect(url).toContain("q=smith")
    expect(url).toContain("class=10A")
    expect(url).toContain("limit=200")
    expect(url).toContain("offset=0")
  })
})

describe("downloadCohortCsv", () => {
  const createObjectURL = vi.fn(() => "blob:test")
  const revokeObjectURL = vi.fn()
  const click = vi.fn()

  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: true,
      blob: async () => new Blob(["csv,data"], { type: "text/csv" }),
      headers: new Headers({
        "Content-Disposition": 'attachment; filename="cohort-report-2026-06-25.csv"',
      }),
    }))
    vi.stubGlobal("URL", {
      createObjectURL,
      revokeObjectURL,
    })
    vi.spyOn(document, "createElement").mockImplementation((tag: string) => {
      if (tag === "a") {
        return { href: "", download: "", click } as unknown as HTMLAnchorElement
      }
      return document.createElement(tag)
    })
  })

  afterEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it("requests export.csv with active filter query string", async () => {
    const fetchMock = vi.mocked(globalThis.fetch)

    await downloadCohortCsv({
      q: "smith",
      class_name: "10A",
      year: "2026",
      status: "incomplete",
    })

    const url = fetchMock.mock.calls[0][0] as string
    expect(url).toContain("/api/v1/students/export.csv?")
    expect(url).toContain("q=smith")
    expect(url).toContain("class=10A")
    expect(url).toContain("year=2026")
    expect(url).toContain("status=incomplete")
    expect(click).toHaveBeenCalled()
    expect(revokeObjectURL).toHaveBeenCalledWith("blob:test")
  })
})
