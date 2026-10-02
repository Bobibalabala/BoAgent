import { ReactNode } from 'react'

interface AppLayoutProps {
  header?: ReactNode
  sidebar?: ReactNode
  children: ReactNode
}

export function AppLayout({ header, sidebar, children }: AppLayoutProps) {
  return (
    <div className="relative flex min-h-screen flex-col bg-background">
      {header}
      <div className="flex-1 flex">
        {sidebar}
        <main className="flex-1 overflow-auto">
          <div className="container py-6">
            {children}
          </div>
        </main>
      </div>
    </div>
  )
}
