import { Link, useLocation, useParams } from "react-router-dom"

import { StudentChecklist } from "@/components/students/StudentChecklist"
import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"
import { useStudentDetail } from "@/hooks/useStudentDetail"
import { StudentNotFoundError } from "@/lib/api"

function LoadingSkeleton() {
  return (
    <div className="space-y-4">
      <Skeleton className="h-8 w-64" />
      <Skeleton className="h-4 w-48" />
      <Skeleton className="h-48 w-full" />
    </div>
  )
}

function NotFoundLayout({
  studentNumber,
  backSearch = "",
}: {
  studentNumber: string
  backSearch?: string
}) {
  return (
    <div className="mx-auto flex w-full max-w-6xl flex-col gap-8">
      <div className="space-y-4">
        <h1 className="text-2xl font-semibold tracking-tight">
          Student not found
        </h1>
        <p className="text-sm text-muted-foreground">
          No student with number &ldquo;{studentNumber}&rdquo; exists in the
          roster.
        </p>
        <Button variant="outline" asChild>
          <Link to={{ pathname: "/students", search: backSearch }}>
            Back to Students
          </Link>
        </Button>
      </div>
    </div>
  )
}

export function StudentDetailPage() {
  const { studentNumber } = useParams<{ studentNumber: string }>()
  const location = useLocation()
  const { data, isLoading, isError, error } = useStudentDetail(studentNumber)

  if (isLoading) {
    return (
      <div className="mx-auto flex w-full max-w-6xl flex-col gap-8">
        <LoadingSkeleton />
      </div>
    )
  }

  if (isError) {
    if (error instanceof StudentNotFoundError) {
      return (
        <NotFoundLayout
          studentNumber={error.studentNumber}
          backSearch={location.search}
        />
      )
    }
    return (
      <div className="mx-auto flex w-full max-w-6xl flex-col gap-8">
        <p className="text-muted-foreground">
          Unable to load student data. Please try again later.
        </p>
      </div>
    )
  }

  if (!data) {
    return null
  }

  const title = data.full_name ?? data.student_number
  const subtitle = `${data.class_name ?? ""} · Year ${data.year ?? ""} · Score ${data.score}`

  return (
    <div className="mx-auto flex w-full max-w-6xl flex-col gap-8">
      <div className="space-y-2">
        <Link
          to={{ pathname: "/students", search: location.search }}
          className="text-sm text-muted-foreground hover:text-foreground"
        >
          ← Students
        </Link>
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
          <p className="text-sm text-muted-foreground">{subtitle}</p>
        </div>
      </div>

      <StudentChecklist checklist={data.checklist} />
    </div>
  )
}
