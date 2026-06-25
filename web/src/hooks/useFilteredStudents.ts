import { useQuery } from "@tanstack/react-query"

import { fetchAllFilteredStudents } from "@/lib/api"
import type { StudentFilters } from "@/lib/filters"

export function useFilteredStudents(filters: StudentFilters) {
  return useQuery({
    queryKey: ["students", "filtered", filters],
    queryFn: () => fetchAllFilteredStudents(filters),
    staleTime: 30_000,
  })
}
