import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import { useLatestScanRun } from "@/hooks/useLatestScanRun"
import type { StudentListItem } from "@/lib/api"
import {
  computeCohortStats,
  getHealthBand,
  getMissingDocsHealthBand,
  type HealthBand,
} from "@/lib/cohort-stats"

interface StatTilesProps {
  students: StudentListItem[] | undefined
  isLoading: boolean
  isError: boolean
}

const healthColorClass: Record<HealthBand, string> = {
  green: "text-green-600",
  amber: "text-amber-600",
  red: "text-red-600",
}

const dateTimeFormatter = new Intl.DateTimeFormat(undefined, {
  dateStyle: "medium",
  timeStyle: "short",
})

function formatRunTimestamp(
  completedAt: string | null | undefined,
  startedAt: string | null | undefined,
): string | null {
  const raw = completedAt ?? startedAt
  if (!raw) {
    return null
  }
  return dateTimeFormatter.format(new Date(raw))
}

function StatTileSkeleton({ className }: { className?: string }) {
  return (
    <Card className={className}>
      <CardHeader>
        <Skeleton className="h-4 w-24" />
      </CardHeader>
      <CardContent>
        <Skeleton className="h-8 w-16" />
      </CardContent>
    </Card>
  )
}

export function StatTiles({ students, isLoading, isError }: StatTilesProps) {
  const { data: latestScanRun, isLoading: scanLoading } = useLatestScanRun()

  if (isLoading || scanLoading) {
    return (
      <div className="grid gap-4 md:grid-cols-4 md:grid-rows-2">
        <StatTileSkeleton className="md:col-span-2 md:row-span-2" />
        <StatTileSkeleton />
        <StatTileSkeleton />
        <StatTileSkeleton className="md:col-start-3 md:row-start-2" />
      </div>
    )
  }

  if (isError) {
    return (
      <Card>
        <CardContent className="py-6 text-muted-foreground">
          Unable to load cohort statistics. Please try again later.
        </CardContent>
      </Card>
    )
  }

  const roster = students ?? []
  const stats = computeCohortStats(roster)
  const completeBand = getHealthBand(stats.completePct)
  const missingBand = getMissingDocsHealthBand(stats.completePct)
  const lastScanTime = latestScanRun
    ? formatRunTimestamp(latestScanRun.completed_at, latestScanRun.started_at)
    : null

  return (
    <div className="grid gap-4 md:grid-cols-4 md:grid-rows-2">
      <Card className="md:col-span-2 md:row-span-2">
        <CardHeader>
          <CardTitle className="text-sm font-medium text-muted-foreground">
            Complete %
          </CardTitle>
        </CardHeader>
        <CardContent className="flex flex-1 items-end pb-6">
          <span
            className={`text-5xl font-bold tabular-nums md:text-6xl ${healthColorClass[completeBand]}`}
          >
            {stats.completePct}%
          </span>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-sm font-medium text-muted-foreground">
            Total students
          </CardTitle>
        </CardHeader>
        <CardContent>
          <span className="text-3xl font-semibold tabular-nums">
            {stats.total}
          </span>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-sm font-medium text-muted-foreground">
            Missing docs
          </CardTitle>
        </CardHeader>
        <CardContent>
          <span
            className={`text-3xl font-semibold tabular-nums ${healthColorClass[missingBand]}`}
          >
            {stats.missingDocs}
          </span>
        </CardContent>
      </Card>

      <Card className="md:col-start-3 md:row-start-2">
        <CardHeader>
          <CardTitle className="text-sm font-medium text-muted-foreground">
            Last scan
          </CardTitle>
        </CardHeader>
        <CardContent>
          <span className="text-sm font-medium text-foreground">
            {lastScanTime ?? "No scan recorded yet"}
          </span>
        </CardContent>
      </Card>
    </div>
  )
}
