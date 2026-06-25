import { cleanup, render, screen } from "@testing-library/react"
import { afterEach, describe, expect, it, vi } from "vitest"
import { MemoryRouter, Route, Routes } from "react-router-dom"

import { StudentNotFoundError } from "@/lib/api"

import { StudentDetailPage } from "./StudentDetailPage"

vi.mock("@/hooks/useStudentDetail", () => ({
  useStudentDetail: vi.fn(),
}))

import { useStudentDetail } from "@/hooks/useStudentDetail"

describe("StudentDetailPage", () => {
  afterEach(() => {
    cleanup()
    vi.clearAllMocks()
  })

  it("preserves filter search params on 404 Back to Students link (WR-02)", () => {
    vi.mocked(useStudentDetail).mockReturnValue({
      data: undefined,
      isLoading: false,
      isError: true,
      error: new StudentNotFoundError("99999"),
    } as unknown as ReturnType<typeof useStudentDetail>)

    render(
      <MemoryRouter initialEntries={["/students/99999?q=smith&class=10A"]}>
        <Routes>
          <Route path="/students/:studentNumber" element={<StudentDetailPage />} />
        </Routes>
      </MemoryRouter>,
    )

    const backLink = screen.getByRole("link", { name: "Back to Students" })
    expect(backLink.getAttribute("href")).toBe("/students?q=smith&class=10A")
  })
})
