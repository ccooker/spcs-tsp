import { useQuery } from "@tanstack/react-query"

import { fetchLatestImportRun } from "@/lib/api"

export function useLatestImportRun() {
  return useQuery({
    queryKey: ["import-runs", "latest"],
    queryFn: fetchLatestImportRun,
    retry: false,
  })
}
