import type { ReactNode } from 'react'

import { AuroraBg } from '@/components/ui/aurora-bg'

interface AppLayoutProps {
  header?: ReactNode
  sidebar?: ReactNode
  children: ReactNode
}

export function AppLayout({ header, sidebar, children }: AppLayoutProps) {
  return (
    <div className="app-shell">
      {/* C 方案 aurora 背景层 */}
      <AuroraBg />

      {sidebar}

      {/* 主列：页内导航 + 内容区 */}
      <div className="app-main">
        {header}
        <main className="main-area">{children}</main>
      </div>
    </div>
  )
}
