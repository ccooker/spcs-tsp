import { NeedsAttentionTable } from "@/components/dashboard/NeedsAttentionTable"
import { RecentActivityPanel } from "@/components/dashboard/RecentActivityPanel"
import { StatTiles } from "@/components/dashboard/StatTiles"
import { Skeleton } from "@/components/ui/skeleton"
import { useStudents } from "@/hooks/useStudents"

export function DashboardPage() {
  const { data: students, isLoading, isError } = useStudents()

  return (
    <div className="mx-auto flex w-full max-w-6xl flex-col gap-8">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Dashboard</h1>
        <p className="text-sm text-muted-foreground">
          Cohort completeness overview and recent import/scan activity.
        </p>
      </div>

      <StatTiles
        students={students}
        isLoading={isLoading}
        isError={isError}
      />

      {isLoading ? (
        <div className="space-y-3">
          <Skeleton className="h-6 w-40" />
          <Skeleton className="h-48 w-full" />
        </div>
      ) : (
        <NeedsAttentionTable students={students} isLoading={isLoading} />
      )}

      <RecentActivityPanel />
    </div>
  )
}
