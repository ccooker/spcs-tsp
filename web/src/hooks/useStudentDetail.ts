import { useQuery } from "@tanstack/react-query"

import { fetchStudentDetail } from "@/lib/api"

export function useStudentDetail(studentNumber: string | undefined) {
  return useQuery({
    queryKey: ["students", "detail", studentNumber],
    queryFn: () => fetchStudentDetail(studentNumber!),
    retry: false,
    enabled: Boolean(studentNumber),
  })
}
