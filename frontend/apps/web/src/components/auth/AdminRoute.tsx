import { Navigate } from 'react-router-dom'

import { useAuthStore } from '@/shared/stores/auth'

interface AdminRouteProps {
  children: React.ReactNode
}

export function AdminRoute({ children }: AdminRouteProps) {
  const role = useAuthStore((state) => state.user?.role)

  if (role !== 'admin') {
    return <Navigate to="/models" replace />
  }

  return <>{children}</>
}
