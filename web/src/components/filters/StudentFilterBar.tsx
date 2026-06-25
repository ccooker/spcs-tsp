import { DownloadIcon, SearchIcon } from "lucide-react"
import { useEffect, useState } from "react"
import { useSearchParams } from "react-router-dom"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { useDebouncedValue } from "@/hooks/useDebouncedValue"
import { useRosterMeta } from "@/hooks/useRosterMeta"
import { downloadCohortCsv } from "@/lib/api"
import {
  filtersFromSearchParams,
  searchParamsFromFilters,
  type StudentFilters,
} from "@/lib/filters"

export function StudentFilterBar() {
  const [searchParams, setSearchParams] = useSearchParams()
  const filters = filtersFromSearchParams(searchParams)
  const [localQ, setLocalQ] = useState(filters.q)
  const debouncedQ = useDebouncedValue(localQ, 300)
  const [exporting, setExporting] = useState(false)
  const [exportError, setExportError] = useState<string | null>(null)
  const { data: meta } = useRosterMeta()

  useEffect(() => {
    setLocalQ(filters.q)
  }, [filters.q])

  useEffect(() => {
    if (localQ !== debouncedQ) {
      return
    }
    const currentQ = searchParams.get("q") ?? ""
    if (debouncedQ !== currentQ) {
      const nextFilters: StudentFilters = {
        ...filtersFromSearchParams(searchParams),
        q: debouncedQ,
      }
      setSearchParams(searchParamsFromFilters(nextFilters), { replace: true })
    }
  }, [debouncedQ, localQ, searchParams, setSearchParams])

  function updateFilters(partial: Partial<StudentFilters>) {
    const nextFilters: StudentFilters = {
      ...filtersFromSearchParams(searchParams),
      ...partial,
    }
    setSearchParams(searchParamsFromFilters(nextFilters), { replace: true })
  }

  function clearFilters() {
    setLocalQ("")
    setSearchParams(new URLSearchParams(), { replace: true })
  }

  async function handleExportCsv() {
    setExporting(true)
    setExportError(null)
    try {
      await downloadCohortCsv({
        ...filtersFromSearchParams(searchParams),
        q: localQ,
      })
    } catch {
      setExportError("Export failed. Check your connection and try again.")
    } finally {
      setExporting(false)
    }
  }

  const hasActiveFilters =
    filters.q !== "" ||
    filters.class_name !== "" ||
    filters.year !== "" ||
    filters.status !== ""

  return (
    <div className="flex flex-col gap-3 rounded-lg border bg-muted/40 p-4">
      <div className="flex flex-wrap items-center gap-3">
        <div className="relative min-w-[200px] max-w-sm flex-1">
          <SearchIcon className="pointer-events-none absolute top-1/2 left-2.5 size-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            className="pl-8"
            placeholder="Search by student number or name"
            value={localQ}
            onChange={(event) => setLocalQ(event.target.value)}
          />
        </div>

        <Select
          value={filters.class_name || "__all__"}
          onValueChange={(value) =>
            updateFilters({ class_name: value === "__all__" ? "" : value })
          }
        >
          <SelectTrigger className="w-[140px]" aria-label="Class">
            <SelectValue placeholder="All classes" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="__all__">All classes</SelectItem>
            {meta?.class_names.map((className) => (
              <SelectItem key={className} value={className}>
                {className}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Select
          value={filters.year || "__all__"}
          onValueChange={(value) =>
            updateFilters({ year: value === "__all__" ? "" : value })
          }
        >
          <SelectTrigger className="w-[120px]" aria-label="Year">
            <SelectValue placeholder="All years" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="__all__">All years</SelectItem>
            {meta?.years.map((year) => (
              <SelectItem key={year} value={year}>
                {year}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Select
          value={filters.status || "__all__"}
          onValueChange={(value) =>
            updateFilters({
              status:
                value === "__all__"
                  ? ""
                  : (value as StudentFilters["status"]),
            })
          }
        >
          <SelectTrigger className="w-[140px]" aria-label="Status">
            <SelectValue placeholder="All" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="__all__">All</SelectItem>
            <SelectItem value="complete">Complete</SelectItem>
            <SelectItem value="incomplete">Incomplete</SelectItem>
          </SelectContent>
        </Select>

        <Button
          variant="outline"
          disabled={exporting}
          onClick={() => void handleExportCsv()}
        >
          <DownloadIcon />
          {exporting ? "Preparing download…" : "Export CSV"}
        </Button>

        {hasActiveFilters ? (
          <Button variant="ghost" onClick={clearFilters}>
            Clear filters
          </Button>
        ) : null}
      </div>

      {exportError ? (
        <p className="text-sm text-destructive">{exportError}</p>
      ) : null}
    </div>
  )
}
