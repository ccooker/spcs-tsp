import { cleanup, fireEvent, render, screen } from "@testing-library/react"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"
import { MemoryRouter, Route, Routes, useSearchParams } from "react-router-dom"

import { downloadCohortCsv } from "@/lib/api"

import { StudentFilterBar } from "./StudentFilterBar"

vi.mock("@/hooks/useRosterMeta", () => ({
  useRosterMeta: () => ({ data: { class_names: [], years: [] } }),
}))

vi.mock("@/lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api")>()
  return {
    ...actual,
    downloadCohortCsv: vi.fn().mockResolvedValue(undefined),
  }
})

function SearchParamsDisplay() {
  const [searchParams] = useSearchParams()
  return <div data-testid="search-params">{searchParams.toString()}</div>
}

function TestApp({ initialEntry = "/students?q=smith" }: { initialEntry?: string }) {
  return (
    <MemoryRouter initialEntries={[initialEntry]}>
      <Routes>
        <Route
          path="/students"
          element={
            <>
              <StudentFilterBar />
              <SearchParamsDisplay />
            </>
          }
        />
      </Routes>
    </MemoryRouter>
  )
}

describe("StudentFilterBar", () => {
  beforeEach(() => {
    vi.useFakeTimers()
    vi.mocked(downloadCohortCsv).mockClear()
  })

  afterEach(() => {
    cleanup()
    vi.useRealTimers()
  })

  it("does not resurrect q param after clear filters when debounce elapses (CR-01)", () => {
    render(<TestApp initialEntry="/students?q=smith" />)

    const input = screen.getByPlaceholderText(
      "Search by student number or name",
    ) as HTMLInputElement
    expect(input.value).toBe("smith")

    fireEvent.click(screen.getByRole("button", { name: "Clear filters" }))

    expect(input.value).toBe("")
    expect(screen.getByTestId("search-params").textContent).toBe("")

    vi.advanceTimersByTime(350)

    expect(input.value).toBe("")
    expect(screen.getByTestId("search-params").textContent).toBe("")
    expect(screen.getByTestId("search-params").textContent).not.toContain("q=")
  })

  it("exports CSV with visible localQ before debounce updates URL (WR-01)", async () => {
    render(<TestApp initialEntry="/students" />)

    const input = screen.getByPlaceholderText(
      "Search by student number or name",
    ) as HTMLInputElement
    fireEvent.change(input, { target: { value: "newterm" } })

    fireEvent.click(screen.getByRole("button", { name: "Export CSV" }))

    await vi.runAllTimersAsync()

    expect(downloadCohortCsv).toHaveBeenCalledTimes(1)
    expect(downloadCohortCsv).toHaveBeenCalledWith(
      expect.objectContaining({ q: "newterm" }),
    )
  })
})
