import { Check, X } from "lucide-react"
import { Link, useLocation, useSearchParams } from "react-router-dom"

import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import type { StudentListItem } from "@/lib/api"
import { filtersFromSearchParams } from "@/lib/filters"
import { cn } from "@/lib/utils"

const EMPTY_STATE_COMMAND =
  "docker compose exec app uv run spcs import-and-scan /app/data/templates/students.csv"

const DOC_COLUMNS = [
  { key: "picture" as const, label: "Picture" },
  { key: "academic" as const, label: "Academic" },
  { key: "eca" as const, label: "ECA" },
  { key: "reference" as const, label: "Reference" },
  { key: "testimonial" as const, label: "Testimonial" },
  { key: "transcript" as const, label: "Transcript" },
]

const STICKY_HEADER =
  "sticky top-0 z-30 bg-muted [&_th]:bg-muted"

const STICKY_COL_1 = "sticky left-0 z-20 min-w-[7rem]"
const STICKY_COL_2 = "sticky left-[7rem] z-20 min-w-[10rem]"
const STICKY_COL_3 = "sticky left-[17rem] z-20 min-w-[6rem]"
const STICKY_COL_4 =
  "sticky left-[23rem] z-20 min-w-[5rem] shadow-[2px_0_4px_-2px_rgba(0,0,0,0.08)]"

interface CompletenessMatrixProps {
  students: StudentListItem[]
  isLoading: boolean
  isFetching: boolean
  isError: boolean
  onClearFilters: () => void
}

function DocumentCell({ present }: { present: boolean }) {
  return (
    <div className="flex size-8 items-center justify-center">
      {present ? (
        <Check className="size-4 text-green-600" aria-label="Present" />
      ) : (
        <X className="size-4 text-red-600" aria-label="Missing" />
      )}
    </div>
  )
}

function LoadingSkeleton() {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Document presence</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="space-y-2">
          {Array.from({ length: 5 }).map((_, index) => (
            <Skeleton key={index} className="h-10 w-full" />
          ))}
        </div>
      </CardContent>
    </Card>
  )
}

export function CompletenessMatrix({
  students,
  isLoading,
  isFetching,
  isError,
  onClearFilters,
}: CompletenessMatrixProps) {
  const location = useLocation()
  const [searchParams] = useSearchParams()
  const filters = filtersFromSearchParams(searchParams)
  const hasActiveFilters =
    filters.q !== "" ||
    filters.class_name !== "" ||
    filters.year !== "" ||
    filters.status !== ""

  if (isLoading) {
    return <LoadingSkeleton />
  }

  if (isError) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Document presence</CardTitle>
        </CardHeader>
        <CardContent className="py-6 text-muted-foreground">
          Unable to load student data. Please try again later.
        </CardContent>
      </Card>
    )
  }

  if (students.length === 0 && !hasActiveFilters) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Document presence</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <p className="text-muted-foreground">No students yet</p>
          <p className="text-sm text-muted-foreground">
            Import a roster and scan document folders to populate the dashboard:
          </p>
          <pre className="overflow-x-auto rounded-md bg-muted p-4 text-sm">
            {EMPTY_STATE_COMMAND}
          </pre>
        </CardContent>
      </Card>
    )
  }

  if (students.length === 0 && hasActiveFilters) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Document presence</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4 py-8 text-center">
          <p className="font-medium">No students match your filters</p>
          <p className="text-sm text-muted-foreground">
            Try clearing filters or broadening your search.
          </p>
          <Button variant="ghost" onClick={onClearFilters}>
            Clear filters
          </Button>
        </CardContent>
      </Card>
    )
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Document presence</CardTitle>
      </CardHeader>
      <CardContent className="p-0">
        <div className="overflow-auto max-h-[calc(100vh-280px)]">
          <Table className={cn(isFetching && "opacity-50")}>
            <TableHeader className={STICKY_HEADER}>
              <TableRow>
                <TableHead className={cn(STICKY_COL_1, "bg-muted")}>
                  Student Number
                </TableHead>
                <TableHead className={cn(STICKY_COL_2, "bg-muted")}>
                  Name
                </TableHead>
                <TableHead className={cn(STICKY_COL_3, "bg-muted")}>
                  Class
                </TableHead>
                <TableHead className={cn(STICKY_COL_4, "bg-muted")}>
                  Year
                </TableHead>
                {DOC_COLUMNS.map((column) => (
                  <TableHead
                    key={column.key}
                    className="truncate"
                    title={column.label}
                  >
                    {column.label}
                  </TableHead>
                ))}
                <TableHead>Score</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {students.map((student) => (
                <TableRow
                  key={student.student_number}
                  className="cursor-pointer hover:bg-muted/50"
                >
                  <Link
                    to={{
                      pathname: `/students/${student.student_number}`,
                      search: location.search,
                    }}
                    className="contents"
                  >
                    <TableCell
                      className={cn(STICKY_COL_1, "bg-background tabular-nums")}
                    >
                      {student.student_number}
                    </TableCell>
                    <TableCell className={cn(STICKY_COL_2, "bg-background")}>
                      {student.full_name ?? ""}
                    </TableCell>
                    <TableCell className={cn(STICKY_COL_3, "bg-background")}>
                      {student.class_name ?? ""}
                    </TableCell>
                    <TableCell className={cn(STICKY_COL_4, "bg-background")}>
                      {student.year ?? ""}
                    </TableCell>
                    {DOC_COLUMNS.map((column) => (
                      <TableCell key={column.key}>
                        <DocumentCell
                          present={student.documents[column.key]}
                        />
                      </TableCell>
                    ))}
                    <TableCell className="tabular-nums">
                      {student.score}
                    </TableCell>
                  </Link>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      </CardContent>
    </Card>
  )
}
