import { Eye, EyeOff, LoaderCircle } from 'lucide-react'
import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { authService } from '@/shared/services/auth'
import { useAuthStore } from '@/shared/stores/auth'
import { ApiError } from '@/shared/utils/api'

interface LoginLocationState {
  from?: string
  username?: string
}

function getInternalDestination(from: unknown) {
  if (typeof from !== 'string' || !from.startsWith('/') || from.startsWith('//')) return '/'
  return from
}

export function LoginPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const login = useAuthStore((state) => state.login)
  const state = (location.state || {}) as LoginLocationState
  const [username, setUsername] = useState(state.username || '')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    if (!username.trim() || !password) {
      setError('请输入用户名和密码')
      return
    }

    setIsSubmitting(true)
    try {
      const data = await authService.login({ username: username.trim(), password })
      login(data)
      navigate(getInternalDestination(state.from), { replace: true })
    } catch (submissionError) {
      setError(
        submissionError instanceof ApiError
          ? submissionError.message
          : '登录失败，请稍后重试',
      )
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <Card className="mx-auto w-full max-w-[420px] shadow-lg shadow-black/10">
      <CardHeader className="space-y-3 p-7 pb-5">
        <CardTitle className="text-2xl">登录 BoAgent</CardTitle>
        <CardDescription>使用你的账号进入 Agent 工作台。</CardDescription>
      </CardHeader>
      <CardContent className="p-7 pt-0">
        <form className="space-y-5" onSubmit={handleSubmit} noValidate>
          <div className="space-y-2">
            <label className="text-sm font-medium" htmlFor="login-username">用户名</label>
            <Input
              id="login-username"
              name="username"
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              autoComplete="username"
              maxLength={50}
              placeholder="输入用户名"
              disabled={isSubmitting}
              aria-invalid={Boolean(error)}
            />
          </div>
          <div className="space-y-2">
            <label className="text-sm font-medium" htmlFor="login-password">密码</label>
            <div className="relative">
              <Input
                id="login-password"
                name="password"
                type={showPassword ? 'text' : 'password'}
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                autoComplete="current-password"
                placeholder="输入密码"
                disabled={isSubmitting}
                className="pr-12"
                aria-invalid={Boolean(error)}
              />
              <button
                type="button"
                className="absolute right-1 top-1 flex min-h-9 min-w-9 items-center justify-center rounded-md text-muted-foreground transition-colors hover:bg-accent hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                onClick={() => setShowPassword((visible) => !visible)}
                aria-label={showPassword ? '隐藏密码' : '显示密码'}
              >
                {showPassword ? <EyeOff aria-hidden="true" /> : <Eye aria-hidden="true" />}
              </button>
            </div>
          </div>
          {error && (
            <p className="rounded-md border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive" role="alert">
              {error}
            </p>
          )}
          <Button className="min-h-11 w-full" type="submit" disabled={isSubmitting}>
            {isSubmitting && <LoaderCircle className="animate-spin" aria-hidden="true" />}
            {isSubmitting ? '登录中…' : '登录'}
          </Button>
        </form>
        <p className="mt-6 text-center text-sm text-muted-foreground">
          还没有账号？{' '}
          <Link className="font-medium text-primary underline-offset-4 hover:underline" to="/register">
            创建账号
          </Link>
        </p>
      </CardContent>
    </Card>
  )
}
