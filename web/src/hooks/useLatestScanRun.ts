import { useQuery } from "@tanstack/react-query"

import { fetchLatestScanRun } from "@/lib/api"

export function useLatestScanRun() {
  return useQuery({
    queryKey: ["scan-runs", "latest"],
    queryFn: fetchLatestScanRun,
    retry: false,
  })
}
