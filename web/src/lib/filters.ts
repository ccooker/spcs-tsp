export interface StudentFilters {
  q: string
  class_name: string
  year: string
  status: "" | "complete" | "incomplete"
}

export function filtersFromSearchParams(params: URLSearchParams): StudentFilters {
  const status = params.get("status")
  return {
    q: params.get("q") ?? "",
    class_name: params.get("class") ?? "",
    year: params.get("year") ?? "",
    status:
      status === "complete" || status === "incomplete" ? status : "",
  }
}

export function searchParamsFromFilters(filters: StudentFilters): URLSearchParams {
  const params = new URLSearchParams()
  if (filters.q) {
    params.set("q", filters.q)
  }
  if (filters.class_name) {
    params.set("class", filters.class_name)
  }
  if (filters.year) {
    params.set("year", filters.year)
  }
  if (filters.status) {
    params.set("status", filters.status)
  }
  return params
}

export function buildFilterQueryString(filters: StudentFilters): string {
  return searchParamsFromFilters(filters).toString()
}
