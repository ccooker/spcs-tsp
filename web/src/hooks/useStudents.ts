import { useQuery } from "@tanstack/react-query"

import { fetchAllStudents } from "@/lib/api"

export function useStudents() {
  return useQuery({
    queryKey: ["students", "all"],
    queryFn: fetchAllStudents,
    staleTime: 30_000,
  })
}
