import { useQuery } from "@tanstack/react-query"

import { fetchRosterMeta } from "@/lib/api"

export function useRosterMeta() {
  return useQuery({
    queryKey: ["students", "meta"],
    queryFn: fetchRosterMeta,
    staleTime: 300_000,
  })
}
