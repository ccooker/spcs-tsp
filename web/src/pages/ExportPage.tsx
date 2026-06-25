import { ExportPanel } from "@/components/export/ExportPanel"

export function ExportPage() {
  return (
    <div className="mx-auto flex w-full max-w-6xl flex-col gap-8">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Export</h1>
        <p className="text-sm text-muted-foreground">
          Download a CSV report matching your current filters.
        </p>
      </div>

      <ExportPanel />
    </div>
  )
}
