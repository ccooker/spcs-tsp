import { Link } from "react-router-dom"

import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import type { StudentListItem } from "@/lib/api"

const EMPTY_STATE_COMMAND =
  "docker compose exec app uv run spcs import-and-scan /app/data/templates/students.csv"

interface NeedsAttentionTableProps {
  students: StudentListItem[] | undefined
  isLoading: boolean
}

export function NeedsAttentionTable({
  students,
  isLoading,
}: NeedsAttentionTableProps) {
  if (isLoading) {
    return null
  }

  const roster = students ?? []

  if (roster.length === 0) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Needs attention</CardTitle>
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

  const preview = roster.slice(0, 10)

  return (
    <Card>
      <CardHeader>
        <CardTitle>Needs attention</CardTitle>
      </CardHeader>
      <CardContent>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Student Number</TableHead>
              <TableHead>Name</TableHead>
              <TableHead>Class</TableHead>
              <TableHead>Score</TableHead>
              <TableHead>Missing Types</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {preview.map((student) => (
              <TableRow
                key={student.student_number}
                className="cursor-pointer hover:bg-muted/50"
              >
                <Link
                  to={`/students/${student.student_number}`}
                  className="contents"
                >
                  <TableCell>{student.student_number}</TableCell>
                  <TableCell>{student.full_name ?? ""}</TableCell>
                  <TableCell>{student.class_name ?? ""}</TableCell>
                  <TableCell>{student.score}</TableCell>
                  <TableCell>{student.missing_types}</TableCell>
                </Link>
              </TableRow>
            ))}
          </TableBody>
        </Table>
        <div className="mt-4">
          <Link
            to="/students"
            className="text-sm text-muted-foreground hover:text-foreground"
          >
            View all students →
          </Link>
        </div>
      </CardContent>
    </Card>
  )
}
