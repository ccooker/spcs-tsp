import { StudentFilterBar } from "@/components/filters/StudentFilterBar"

export function StudentsPage() {
  return (
    <div className="mx-auto flex w-full max-w-6xl flex-col gap-8">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Students</h1>
        <p className="text-sm text-muted-foreground">
          Search and filter the roster by class, year, or completeness status.
        </p>
      </div>

      <StudentFilterBar />

      <div aria-hidden="true" className="min-h-[200px] rounded-lg border border-dashed" />
    </div>
  )
}
