import { describe, expect, it } from "vitest"

import {
  filtersFromSearchParams,
  searchParamsFromFilters,
  type StudentFilters,
} from "./filters"

describe("filtersFromSearchParams", () => {
  it("returns empty filters when params are absent", () => {
    expect(filtersFromSearchParams(new URLSearchParams())).toEqual({
      q: "",
      class_name: "",
      year: "",
      status: "",
    })
  })

  it("parses partial filters from URL params", () => {
    const params = new URLSearchParams({ q: "smith", class: "10A", year: "2026" })
    expect(filtersFromSearchParams(params)).toEqual({
      q: "smith",
      class_name: "10A",
      year: "2026",
      status: "",
    })
  })

  it("parses status complete and incomplete", () => {
    expect(
      filtersFromSearchParams(new URLSearchParams({ status: "complete" })).status,
    ).toBe("complete")
    expect(
      filtersFromSearchParams(new URLSearchParams({ status: "incomplete" })).status,
    ).toBe("incomplete")
  })

  it("ignores invalid status values", () => {
    expect(
      filtersFromSearchParams(new URLSearchParams({ status: "unknown" })).status,
    ).toBe("")
  })
})

describe("searchParamsFromFilters", () => {
  it("omits empty q and status-all", () => {
    const filters: StudentFilters = {
      q: "",
      class_name: "",
      year: "",
      status: "",
    }
    expect(searchParamsFromFilters(filters).toString()).toBe("")
  })

  it("emits class and year only when set", () => {
    const params = searchParamsFromFilters({
      q: "",
      class_name: "10A",
      year: "2026",
      status: "",
    })
    expect(params.get("class")).toBe("10A")
    expect(params.get("year")).toBe("2026")
    expect(params.has("q")).toBe(false)
    expect(params.has("status")).toBe(false)
  })

  it("round-trips full filter state", () => {
    const original: StudentFilters = {
      q: "S001",
      class_name: "10A",
      year: "2026",
      status: "incomplete",
    }
    const roundTrip = filtersFromSearchParams(searchParamsFromFilters(original))
    expect(roundTrip).toEqual(original)
  })
})

describe("buildFilterQueryString", () => {
  it("maps class_name to class query param", async () => {
    const { buildFilterQueryString } = await import("./filters")
    const qs = buildFilterQueryString({
      q: "test",
      class_name: "10A",
      year: "",
      status: "",
    })
    expect(qs).toContain("q=test")
    expect(qs).toContain("class=10A")
    expect(qs).not.toContain("class_name")
  })
})
