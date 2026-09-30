import { Bot, Moon, Sun } from 'lucide-react'
import { Link } from 'react-router-dom'

import { Button } from '@/components/ui/button'
import { useTheme } from '@/shared/providers/ThemeProvider'

interface AuthLayoutProps {
  children: React.ReactNode
}

export function AuthLayout({ children }: AuthLayoutProps) {
  const { theme, toggleTheme } = useTheme()

  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="flex h-16 items-center justify-between border-b px-5 sm:px-8">
        <Link to="/" className="flex items-center gap-2 font-semibold tracking-tight">
          <span className="flex h-8 w-8 items-center justify-center rounded-md bg-primary text-primary-foreground">
            <Bot className="h-4 w-4" aria-hidden="true" />
          </span>
          <span>BoAgent</span>
        </Link>
        <Button
          type="button"
          variant="ghost"
          size="icon"
          className="min-h-11 min-w-11"
          onClick={toggleTheme}
          aria-label={theme === 'dark' ? '切换为亮色主题' : '切换为暗色主题'}
        >
          {theme === 'dark' ? <Sun aria-hidden="true" /> : <Moon aria-hidden="true" />}
        </Button>
      </header>
      <main className="relative flex min-h-[calc(100vh-4rem)] items-center justify-center overflow-hidden px-5 py-10 sm:px-8">
        <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_top_right,hsl(var(--primary)/0.14),transparent_38%)]" />
        <div className="relative grid w-full max-w-5xl items-center gap-12 lg:grid-cols-[1fr_420px]">
          <section className="hidden space-y-6 lg:block">
            <p className="text-sm font-medium uppercase tracking-[0.24em] text-primary">AI Agent workspace</p>
            <h1 className="max-w-xl text-5xl font-semibold leading-tight tracking-tight">
              把想法变成可运行的 Agent。
            </h1>
            <p className="max-w-lg text-lg leading-8 text-muted-foreground">
              在一个清晰、可控的工作台中配置模型、工具与记忆，构建属于你的智能工作流。
            </p>
          </section>
          <div className="w-full">{children}</div>
        </div>
      </main>
    </div>
  )
}
