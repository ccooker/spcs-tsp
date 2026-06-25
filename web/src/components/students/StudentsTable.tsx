import { Link, useLocation, useSearchParams } from "react-router-dom"

import { Badge } from "@/components/ui/badge"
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

interface StudentsTableProps {
  students: StudentListItem[]
  isLoading: boolean
  isFetching: boolean
  isError: boolean
  onClearFilters: () => void
}

function LoadingSkeleton() {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Roster</CardTitle>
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

export function StudentsTable({
  students,
  isLoading,
  isFetching,
  isError,
  onClearFilters,
}: StudentsTableProps) {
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
          <CardTitle>Roster</CardTitle>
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
          <CardTitle>Roster</CardTitle>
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
          <CardTitle>Roster</CardTitle>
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
        <CardTitle>Roster</CardTitle>
      </CardHeader>
      <CardContent>
        <Table className={cn(isFetching && "opacity-50")}>
          <TableHeader>
            <TableRow>
              <TableHead>Student Number</TableHead>
              <TableHead>Name</TableHead>
              <TableHead>Class</TableHead>
              <TableHead>Year</TableHead>
              <TableHead>Score</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Missing Types</TableHead>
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
                  <TableCell className="tabular-nums">
                    {student.student_number}
                  </TableCell>
                  <TableCell>{student.full_name ?? ""}</TableCell>
                  <TableCell>{student.class_name ?? ""}</TableCell>
                  <TableCell>{student.year ?? ""}</TableCell>
                  <TableCell className="tabular-nums">
                    {student.score}
                  </TableCell>
                  <TableCell>
                    <Badge
                      variant={
                        student.status === "Complete" ? "secondary" : "outline"
                      }
                    >
                      {student.status}
                    </Badge>
                  </TableCell>
                  <TableCell>{student.missing_types}</TableCell>
                </Link>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  )
}
