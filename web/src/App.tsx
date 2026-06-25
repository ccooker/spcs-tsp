import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { BrowserRouter, Route, Routes } from "react-router-dom"

import { DashboardLayout } from "@/components/layout/DashboardLayout"
import { DashboardPage } from "@/pages/DashboardPage"
import { ExportPage } from "@/pages/ExportPage"
import { MatrixPage } from "@/pages/MatrixPage"
import { StudentsPage } from "@/pages/StudentsPage"
import { TooltipProvider } from "@/components/ui/tooltip"

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      retry: 1,
    },
  },
})

function StudentDetailPlaceholder() {
  return <div />
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <TooltipProvider>
        <BrowserRouter>
          <Routes>
            <Route element={<DashboardLayout />}>
              <Route path="/" element={<DashboardPage />} />
              <Route path="/matrix" element={<MatrixPage />} />
              <Route path="/students" element={<StudentsPage />} />
              <Route path="/export" element={<ExportPage />} />
              <Route
                path="/students/:studentNumber"
                element={<StudentDetailPlaceholder />}
              />
            </Route>
          </Routes>
        </BrowserRouter>
      </TooltipProvider>
    </QueryClientProvider>
  )
}

export default App
