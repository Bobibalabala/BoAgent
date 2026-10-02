import { LogOut } from 'lucide-react'
import { useNavigate } from 'react-router-dom'

import { useAuthStore } from '@/shared/stores/auth'

import { ThemeToggle } from './ThemeToggle'

export function AppHeader() {
  const navigate = useNavigate()
  const user = useAuthStore((state) => state.user)
  const logout = useAuthStore((state) => state.logout)

  function handleLogout() {
    logout()
    navigate('/login', { replace: true })
  }

  return (
    <header className="sticky top-0 z-50 w-full border-b border-border/80 bg-card/85 backdrop-blur supports-[backdrop-filter]:bg-card/70">
      <div className="container flex h-14 items-center">
        <div className="mr-4 flex">
          <a className="mr-6 flex items-center gap-2.5" href="/">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-sm font-bold text-primary-foreground shadow-sm shadow-primary/20">B</span>
            <span className="text-xl font-bold tracking-tight text-foreground">BoAgent</span>
          </a>
        </div>
        <div className="flex flex-1 items-center justify-end space-x-2">
          {user && <span className="hidden text-sm text-muted-foreground sm:block">{user.nickname}</span>}
          <ThemeToggle />
          <button
            type="button"
            className="flex min-h-11 min-w-11 items-center justify-center rounded-md text-muted-foreground transition-colors hover:bg-accent hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            onClick={handleLogout}
            aria-label="退出登录"
            title="退出登录"
          >
            <LogOut aria-hidden="true" className="h-4 w-4" />
          </button>
        </div>
      </div>
    </header>
  )
}
