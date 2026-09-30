import { useEffect } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'

import { AuthLayout } from '@/components/auth/AuthLayout'
import { ProtectedRoute } from '@/components/auth/ProtectedRoute'
import { AppHeader } from '@/components/layout/AppHeader'
import { AppLayout } from '@/components/layout/AppLayout'
import { AppSidebar } from '@/components/layout/AppSidebar'
import { LoginPage } from '@/pages/login'
import { NotFoundPage } from '@/pages/404'
import { IndexPage } from '@/pages/index'
import { RegisterPage } from '@/pages/register'
import { ThemeProvider } from '@/shared/providers/ThemeProvider'
import { useAuthStore } from '@/shared/stores/auth'

function App() {
  const restoreSession = useAuthStore((state) => state.restoreSession)

  useEffect(() => {
    void restoreSession()
  }, [restoreSession])

  return (
    <ThemeProvider defaultTheme="dark">
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<AuthLayout><LoginPage /></AuthLayout>} />
          <Route path="/register" element={<AuthLayout><RegisterPage /></AuthLayout>} />
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <AppLayout header={<AppHeader />} sidebar={<AppSidebar />}>
                  <IndexPage />
                </AppLayout>
              </ProtectedRoute>
            }
          />
          <Route path="/404" element={<NotFoundPage />} />
          <Route path="*" element={<Navigate to="/404" replace />} />
        </Routes>
      </BrowserRouter>
    </ThemeProvider>
  )
}

export default App
