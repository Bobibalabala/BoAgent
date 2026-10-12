import { Bot, Boxes, Settings2, Wrench, Cable } from 'lucide-react'
import { NavLink } from 'react-router-dom'

import { useAuthStore } from '@/shared/stores/auth'
import { cn } from '@/shared/utils/cn'

export function AppSidebar() {
  const role = useAuthStore((state) => state.user?.role)

  return (
    <aside className="hidden w-64 border-r border-sidebar-border bg-sidebar md:block">
      <nav className="space-y-1 p-3" aria-label="主导航">
        <NavLink
          to="/agents"
          className={({ isActive }) => cn('group flex h-10 items-center gap-3 rounded-xl px-3 text-sm text-sidebar-foreground/65 transition-colors hover:bg-sidebar-accent/60 hover:text-sidebar-foreground', isActive && 'bg-sidebar-accent font-medium text-sidebar-accent-foreground shadow-sm')}
        >
          <Bot className="h-4 w-4 text-primary" />
          Agent 管理
        </NavLink>
        <NavLink
          to="/models"
          className={({ isActive }) => cn('group flex h-10 items-center gap-3 rounded-xl px-3 text-sm text-sidebar-foreground/65 transition-colors hover:bg-sidebar-accent/60 hover:text-sidebar-foreground', isActive && 'bg-sidebar-accent font-medium text-sidebar-accent-foreground shadow-sm')}
        >
          <Boxes className="h-4 w-4 text-primary" />
          模型目录
        </NavLink>
        <NavLink
          to="/tools"
          className={({ isActive }) => cn('group flex h-10 items-center gap-3 rounded-xl px-3 text-sm text-sidebar-foreground/65 transition-colors hover:bg-sidebar-accent/60 hover:text-sidebar-foreground', isActive && 'bg-sidebar-accent font-medium text-sidebar-accent-foreground shadow-sm')}
        >
          <Wrench className="h-4 w-4 text-primary" />
          工具目录
        </NavLink>
        {role === 'admin' && (
          <NavLink
            to="/mcps"
            className={({ isActive }) => cn('group flex h-10 items-center gap-3 rounded-xl px-3 text-sm text-sidebar-foreground/65 transition-colors hover:bg-sidebar-accent/60 hover:text-sidebar-foreground', isActive && 'bg-sidebar-accent font-medium text-sidebar-accent-foreground shadow-sm')}
          >
            <Cable className="h-4 w-4 text-amber-400" />
            MCP 管理
          </NavLink>
        )}
        {role === 'admin' && (
          <NavLink
            to="/admin/tools"
            className={({ isActive }) => cn('group flex h-10 items-center gap-3 rounded-xl px-3 text-sm text-sidebar-foreground/65 transition-colors hover:bg-sidebar-accent/60 hover:text-sidebar-foreground', isActive && 'bg-sidebar-accent font-medium text-sidebar-accent-foreground shadow-sm')}
          >
            <Settings2 className="h-4 w-4 text-amber-400" />
            工具管理
          </NavLink>
        )}
        {role === 'admin' && (
          <NavLink
            to="/admin/models"
            className={({ isActive }) => cn('group flex h-10 items-center gap-3 rounded-xl px-3 text-sm text-sidebar-foreground/65 transition-colors hover:bg-sidebar-accent/60 hover:text-sidebar-foreground', isActive && 'bg-sidebar-accent font-medium text-sidebar-accent-foreground shadow-sm')}
          >
            <Settings2 className="h-4 w-4 text-amber-400" />
            模型管理
          </NavLink>
        )}
      </nav>
    </aside>
  )
}
