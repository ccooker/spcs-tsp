import { useSearchParams } from "react-router-dom"

import { StudentFilterBar } from "@/components/filters/StudentFilterBar"
import { StudentsTable } from "@/components/students/StudentsTable"
import { useFilteredStudents } from "@/hooks/useFilteredStudents"
import { filtersFromSearchParams } from "@/lib/filters"

export function StudentsPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const filters = filtersFromSearchParams(searchParams)
  const { data, isLoading, isFetching, isError } =
    useFilteredStudents(filters)

  function handleClearFilters() {
    setSearchParams(new URLSearchParams(), { replace: true })
  }

  return (
    <div className="mx-auto flex w-full max-w-6xl flex-col gap-8">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Students</h1>
        <p className="text-sm text-muted-foreground">
          Search and filter the roster by class, year, or completeness status.
        </p>
      </div>

      <StudentFilterBar />

      <StudentsTable
        students={data ?? []}
        isLoading={isLoading}
        isFetching={isFetching}
        isError={isError}
        onClearFilters={handleClearFilters}
      />
    </div>
  )
}
