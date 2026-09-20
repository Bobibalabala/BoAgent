import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { ThemeProvider } from '@/shared/providers/ThemeProvider'
import { AppLayout } from '@/components/layout/AppLayout'
import { AppHeader } from '@/components/layout/AppHeader'
import { AppSidebar } from '@/components/layout/AppSidebar'
import { IndexPage } from '@/pages/index'
import { NotFoundPage } from '@/pages/404'

function App() {
  return (
    <ThemeProvider defaultTheme="dark">
      <BrowserRouter>
        <AppLayout header={<AppHeader />} sidebar={<AppSidebar />}>
          <Routes>
            <Route path="/" element={<IndexPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Routes>
        </AppLayout>
      </BrowserRouter>
    </ThemeProvider>
  )
}

export default App
