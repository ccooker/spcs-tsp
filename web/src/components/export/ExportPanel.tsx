import { Download } from "lucide-react"
import { useState } from "react"
import { useSearchParams } from "react-router-dom"

import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { downloadCohortCsv } from "@/lib/api"
import { filtersFromSearchParams } from "@/lib/filters"

function formatStatus(status: "" | "complete" | "incomplete"): string {
  if (status === "complete") {
    return "Complete"
  }
  if (status === "incomplete") {
    return "Incomplete"
  }
  return "All"
}

function hasActiveFilters(filters: ReturnType<typeof filtersFromSearchParams>): boolean {
  return Boolean(
    filters.q || filters.class_name || filters.year || filters.status,
  )
}

export function ExportPanel() {
  const [searchParams] = useSearchParams()
  const filters = filtersFromSearchParams(searchParams)
  const [isExporting, setIsExporting] = useState(false)
  const [exportError, setExportError] = useState(false)

  async function handleDownload() {
    setIsExporting(true)
    setExportError(false)
    try {
      await downloadCohortCsv(filters)
    } catch {
      setExportError(true)
    } finally {
      setIsExporting(false)
    }
  }

  const active = hasActiveFilters(filters)

  return (
    <div className="flex flex-col gap-6">
      <Card>
        <CardHeader>
          <CardTitle>Exporting students matching:</CardTitle>
        </CardHeader>
        <CardContent>
          {!active ? (
            <p className="text-sm text-muted-foreground">
              All students (no filters applied)
            </p>
          ) : (
            <dl className="space-y-2 text-sm">
              {filters.q ? (
                <div className="flex gap-2">
                  <dt className="text-muted-foreground">Search</dt>
                  <dd>&ldquo;{filters.q}&rdquo;</dd>
                </div>
              ) : null}
              <div className="flex gap-2">
                <dt className="text-muted-foreground">Class</dt>
                <dd>{filters.class_name || "All classes"}</dd>
              </div>
              <div className="flex gap-2">
                <dt className="text-muted-foreground">Year</dt>
                <dd>{filters.year || "All years"}</dd>
              </div>
              <div className="flex gap-2">
                <dt className="text-muted-foreground">Status</dt>
                <dd>{formatStatus(filters.status)}</dd>
              </div>
            </dl>
          )}
        </CardContent>
      </Card>

      <div className="flex flex-col gap-2">
        <Button
          variant="default"
          className="w-auto"
          disabled={isExporting}
          onClick={handleDownload}
        >
          <Download className="size-4" />
          {isExporting ? "Preparing download…" : "Download CSV"}
        </Button>
        {exportError ? (
          <p className="text-sm text-destructive">
            Export failed. Check your connection and try again.
          </p>
        ) : null}
      </div>
    </div>
  )
}
