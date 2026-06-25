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
import type { ChecklistItem } from "@/lib/api"
import { cn } from "@/lib/utils"

interface StudentChecklistProps {
  checklist: ChecklistItem[]
}

function statusClass(status: string): string {
  if (status.toLowerCase() === "present") {
    return "text-green-600"
  }
  return "text-red-600"
}

export function StudentChecklist({ checklist }: StudentChecklistProps) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Document checklist</CardTitle>
      </CardHeader>
      <CardContent>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Document Type</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Path</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {checklist.map((item) => (
              <TableRow key={item.document_type_name}>
                <TableCell>{item.document_type_name}</TableCell>
                <TableCell className={cn(statusClass(item.status))}>
                  {item.status}
                </TableCell>
                <TableCell className="font-mono text-xs">
                  {item.path || "MISSING"}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  )
}
