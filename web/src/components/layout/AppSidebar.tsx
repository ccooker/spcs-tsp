import {
  DownloadIcon,
  Grid3x3Icon,
  LayoutDashboardIcon,
  UsersIcon,
} from "lucide-react"
import { NavLink, useMatch } from "react-router-dom"

import {
  Sidebar,
  SidebarContent,
  SidebarGroup,
  SidebarGroupContent,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from "@/components/ui/sidebar"

export function AppSidebar() {
  const dashboardActive = Boolean(useMatch({ path: "/", end: true }))
  const matrixActive = Boolean(useMatch({ path: "/matrix", end: true }))
  const studentsListActive = Boolean(useMatch({ path: "/students", end: true }))
  const studentsDetailActive = Boolean(useMatch("/students/:studentNumber"))
  const exportActive = Boolean(useMatch({ path: "/export", end: true }))

  const items = [
    {
      to: "/",
      label: "Dashboard",
      icon: LayoutDashboardIcon,
      end: true,
      isActive: dashboardActive,
    },
    {
      to: "/matrix",
      label: "Matrix",
      icon: Grid3x3Icon,
      end: true,
      isActive: matrixActive,
    },
    {
      to: "/students",
      label: "Students",
      icon: UsersIcon,
      end: true,
      isActive: studentsListActive || studentsDetailActive,
    },
    {
      to: "/export",
      label: "Export",
      icon: DownloadIcon,
      end: true,
      isActive: exportActive,
    },
  ] as const

  return (
    <Sidebar>
      <SidebarHeader className="border-b border-sidebar-border px-4 py-4">
        <div className="flex flex-col gap-0.5">
          <span className="text-sm font-semibold leading-tight text-sidebar-foreground">
            SPCS Student Transcript System
          </span>
          <span className="text-xs text-sidebar-foreground/70">
            Admin Dashboard
          </span>
        </div>
      </SidebarHeader>
      <SidebarContent>
        <SidebarGroup>
          <SidebarGroupContent>
            <SidebarMenu>
              {items.map(({ to, label, icon: Icon, end, isActive }) => (
                <SidebarMenuItem key={to}>
                  <SidebarMenuButton asChild isActive={isActive} tooltip={label}>
                    <NavLink to={to} end={end}>
                      <Icon />
                      <span>{label}</span>
                    </NavLink>
                  </SidebarMenuButton>
                </SidebarMenuItem>
              ))}
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarContent>
    </Sidebar>
  )
}
