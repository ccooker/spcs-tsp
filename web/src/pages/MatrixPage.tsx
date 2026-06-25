import { StudentFilterBar } from "@/components/filters/StudentFilterBar"

export function MatrixPage() {
  return (
    <div className="mx-auto flex w-full max-w-6xl flex-col gap-8">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">
          Completeness matrix
        </h1>
        <p className="text-sm text-muted-foreground">
          View all students and document presence at a glance.
        </p>
      </div>

      <StudentFilterBar />

      <div aria-hidden="true" className="min-h-[200px] rounded-lg border border-dashed" />
    </div>
  )
}
