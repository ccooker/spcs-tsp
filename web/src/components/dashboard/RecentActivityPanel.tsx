import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import { useLatestImportRun } from "@/hooks/useLatestImportRun"
import { useLatestScanRun } from "@/hooks/useLatestScanRun"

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

function formatCount(value: number | null | undefined): string {
  if (value === null || value === undefined) {
    return "—"
  }
  return String(value)
}

function ActivityCardSkeleton() {
  return (
    <div className="space-y-3">
      <Skeleton className="h-5 w-32" />
      <Skeleton className="h-4 w-full" />
      <Skeleton className="h-4 w-3/4" />
      <Skeleton className="h-4 w-2/3" />
    </div>
  )
}

export function RecentActivityPanel() {
  const {
    data: importRun,
    isLoading: importLoading,
    isError: importError,
  } = useLatestImportRun()
  const {
    data: scanRun,
    isLoading: scanLoading,
    isError: scanError,
  } = useLatestScanRun()

  const isLoading = importLoading || scanLoading

  return (
    <Card>
      <CardHeader>
        <CardTitle>Recent activity</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="grid gap-6 md:grid-cols-2">
          {isLoading ? (
            <>
              <ActivityCardSkeleton />
              <ActivityCardSkeleton />
            </>
          ) : (
            <>
              <div className="space-y-2">
                <h3 className="text-sm font-medium">Last Import</h3>
                {importError ? (
                  <p className="text-sm text-muted-foreground">
                    Unable to load import activity.
                  </p>
                ) : importRun ? (
                  <dl className="space-y-1 text-sm">
                    <div className="flex justify-between gap-4">
                      <dt className="text-muted-foreground">Status</dt>
                      <dd>{importRun.status ?? "—"}</dd>
                    </div>
                    <div className="flex justify-between gap-4">
                      <dt className="text-muted-foreground">Rows accepted</dt>
                      <dd>{formatCount(importRun.success_count)}</dd>
                    </div>
                    <div className="flex justify-between gap-4">
                      <dt className="text-muted-foreground">Rows rejected</dt>
                      <dd>{formatCount(importRun.error_count)}</dd>
                    </div>
                    <div className="flex justify-between gap-4">
                      <dt className="text-muted-foreground">Timestamp</dt>
                      <dd>
                        {formatRunTimestamp(
                          importRun.completed_at,
                          importRun.started_at,
                        ) ?? "—"}
                      </dd>
                    </div>
                  </dl>
                ) : (
                  <p className="text-sm text-muted-foreground">
                    No import recorded yet
                  </p>
                )}
              </div>

              <div className="space-y-2">
                <h3 className="text-sm font-medium">Last Scan</h3>
                {scanError ? (
                  <p className="text-sm text-muted-foreground">
                    Unable to load scan activity.
                  </p>
                ) : scanRun ? (
                  <dl className="space-y-1 text-sm">
                    <div className="flex justify-between gap-4">
                      <dt className="text-muted-foreground">Status</dt>
                      <dd>{scanRun.status ?? "—"}</dd>
                    </div>
                    <div className="flex justify-between gap-4">
                      <dt className="text-muted-foreground">Files linked</dt>
                      <dd>{formatCount(scanRun.files_linked)}</dd>
                    </div>
                    <div className="flex justify-between gap-4">
                      <dt className="text-muted-foreground">Orphans found</dt>
                      <dd>{formatCount(scanRun.orphans_found)}</dd>
                    </div>
                    <div className="flex justify-between gap-4">
                      <dt className="text-muted-foreground">Timestamp</dt>
                      <dd>
                        {formatRunTimestamp(
                          scanRun.completed_at,
                          scanRun.started_at,
                        ) ?? "—"}
                      </dd>
                    </div>
                  </dl>
                ) : (
                  <p className="text-sm text-muted-foreground">
                    No scan recorded yet
                  </p>
                )}
              </div>
            </>
          )}
        </div>
      </CardContent>
    </Card>
  )
}
