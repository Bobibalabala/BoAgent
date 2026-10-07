import { ReactNode } from 'react'

interface AppLayoutProps {
  header?: ReactNode
  sidebar?: ReactNode
  children: ReactNode
}

export function AppLayout({ header, sidebar, children }: AppLayoutProps) {
  return (
    <div className="relative flex h-screen flex-col overflow-hidden bg-background">
      {header}
      <div className="flex min-h-0 flex-1">
        {sidebar}
        <main className="min-h-0 flex-1 overflow-auto">
          <div className="container h-full min-h-0 py-6">
            {children}
          </div>
        </main>
      </div>
    </div>
  )
}
