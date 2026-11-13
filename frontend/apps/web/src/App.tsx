import { useEffect } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'

import { AdminRoute } from '@/components/auth/AdminRoute'
import { AuthLayout } from '@/components/auth/AuthLayout'
import { ProtectedRoute } from '@/components/auth/ProtectedRoute'
import { AppHeader } from '@/components/layout/AppHeader'
import { AppLayout } from '@/components/layout/AppLayout'
import { AppSidebar } from '@/components/layout/AppSidebar'
import { LoginPage } from '@/pages/login'
import { AgentEditorPage } from '@/pages/agent-editor'
import { ChatPage } from '@/pages/chat'
import { AgentsPage } from '@/pages/agents'
import { ModelAdminPage } from '@/pages/model-admin'
import { ModelsPage } from '@/pages/models'
import { ToolCatalogPage } from '@/pages/tools'
import { McpManagementPage } from '@/pages/mcps'
import { SkillsPage } from '@/pages/skills'
import { SessionsPage } from '@/features/sessions/SessionsPage'
import { SkillDetailPage } from '@/pages/skill-detail'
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
          <Route
            path="/models"
            element={
              <ProtectedRoute>
                <AppLayout header={<AppHeader />} sidebar={<AppSidebar />}>
                  <ModelsPage />
                </AppLayout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/tools"
            element={
              <ProtectedRoute>
                <AppLayout header={<AppHeader />} sidebar={<AppSidebar />}>
                  <ToolCatalogPage />
                </AppLayout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/mcps"
            element={
              <ProtectedRoute>
                <AdminRoute>
                  <AppLayout header={<AppHeader />} sidebar={<AppSidebar />}>
                    <McpManagementPage />
                  </AppLayout>
                </AdminRoute>
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/tools"
            element={
              <ProtectedRoute>
                <AdminRoute>
                  <AppLayout header={<AppHeader />} sidebar={<AppSidebar />}>
                    <ToolCatalogPage admin />
                  </AppLayout>
                </AdminRoute>
              </ProtectedRoute>
            }
          />
          <Route
            path="/skills"
            element={
              <ProtectedRoute>
                <AppLayout header={<AppHeader />} sidebar={<AppSidebar />}>
                  <SkillsPage />
                </AppLayout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/skills/new"
            element={
              <ProtectedRoute>
                <AppLayout header={<AppHeader />} sidebar={<AppSidebar />}>
                  <SkillDetailPage />
                </AppLayout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/skills/:skillId"
            element={
              <ProtectedRoute>
                <AppLayout header={<AppHeader />} sidebar={<AppSidebar />}>
                  <SkillDetailPage />
                </AppLayout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/sessions"
            element={
              <ProtectedRoute>
                <AppLayout header={<AppHeader />} sidebar={<AppSidebar />}>
                  <SessionsPage />
                </AppLayout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/agents"
            element={
              <ProtectedRoute>
                <AppLayout header={<AppHeader />} sidebar={<AppSidebar />}>
                  <AgentsPage />
                </AppLayout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/agents/new"
            element={
              <ProtectedRoute>
                <AppLayout header={<AppHeader />} sidebar={<AppSidebar />}>
                  <AgentEditorPage />
                </AppLayout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/agents/:agentId"
            element={
              <ProtectedRoute>
                <AppLayout header={<AppHeader />} sidebar={<AppSidebar />}>
                  <AgentEditorPage />
                </AppLayout>
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/models"
            element={
              <ProtectedRoute>
                <AdminRoute>
                  <AppLayout header={<AppHeader />} sidebar={<AppSidebar />}>
                    <ModelAdminPage />
                  </AppLayout>
                </AdminRoute>
              </ProtectedRoute>
            }
          />
          <Route
            path="/chat/:agentId"
            element={
              <ProtectedRoute>
                <ChatPage />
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
