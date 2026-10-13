import { LogOut } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'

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
    <header className="app-header">
      <div className="header-inner">
        <Link to="/" className="header-brand" aria-label="BoAgent 首页">
          <span className="brand-mark">B</span>
          <strong>BoAgent</strong>
        </Link>
        {user && <span className="header-user">{user.nickname}</span>}
        <ThemeToggle />
        <button
          type="button"
          className="header-logout"
          onClick={handleLogout}
          aria-label="退出登录"
          title="退出登录"
        >
          <LogOut aria-hidden="true" />
        </button>
      </div>
    </header>
  )
}
