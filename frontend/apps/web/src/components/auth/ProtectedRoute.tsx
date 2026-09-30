import { Navigate, useLocation } from 'react-router-dom'

import { useAuthStore } from '@/shared/stores/auth'

interface ProtectedRouteProps {
  children: React.ReactNode
}

export function ProtectedRoute({ children }: ProtectedRouteProps) {
  const location = useLocation()
  const isInitialized = useAuthStore((state) => state.isInitialized)
  const user = useAuthStore((state) => state.user)

  if (!isInitialized) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center text-sm text-muted-foreground" role="status">
        正在恢复登录状态…
      </div>
    )
  }

  if (!user) {
    return (
      <Navigate
        to="/login"
        replace
        state={{ from: `${location.pathname}${location.search}${location.hash}` }}
      />
    )
  }

  return <>{children}</>
}
