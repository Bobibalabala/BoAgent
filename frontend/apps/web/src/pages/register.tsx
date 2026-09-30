import { Eye, EyeOff, LoaderCircle } from 'lucide-react'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { authService } from '@/shared/services/auth'
import { ApiError } from '@/shared/utils/api'

export function RegisterPage() {
  const navigate = useNavigate()
  const [form, setForm] = useState({ username: '', password: '', email: '', nickname: '' })
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)

  function updateField(field: keyof typeof form, value: string) {
    setForm((current) => ({ ...current, [field]: value }))
    setError('')
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    if (!form.username.trim() || !form.password) {
      setError('请输入用户名和密码')
      return
    }
    if (new TextEncoder().encode(form.password).length > 72) {
      setError('密码不能超过 72 个 UTF-8 字节')
      return
    }

    setIsSubmitting(true)
    try {
      await authService.register({
        username: form.username.trim(),
        password: form.password,
        email: form.email.trim() || undefined,
        nickname: form.nickname.trim() || undefined,
      })
      setForm((current) => ({ ...current, password: '' }))
      setSuccess(true)
      window.setTimeout(() => {
        navigate('/login', { replace: true, state: { username: form.username.trim() } })
      }, 900)
    } catch (submissionError) {
      setError(submissionError instanceof ApiError ? submissionError.message : '注册失败，请稍后重试')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <Card className="mx-auto w-full max-w-[480px] shadow-lg shadow-black/10">
      <CardHeader className="space-y-3 p-7 pb-5">
        <CardTitle className="text-2xl">创建 BoAgent 账号</CardTitle>
        <CardDescription>注册后即可开始配置和运行你的 Agent。</CardDescription>
      </CardHeader>
      <CardContent className="p-7 pt-0">
        {success ? (
          <div className="space-y-4" role="status">
            <p className="rounded-md border border-primary/30 bg-primary/10 px-3 py-3 text-sm text-primary">注册成功，请登录你的新账号。</p>
            <Button className="min-h-11 w-full" onClick={() => navigate('/login', { replace: true })}>前往登录</Button>
          </div>
        ) : (
          <form className="space-y-4" onSubmit={handleSubmit} noValidate>
            <div className="space-y-2">
              <label className="text-sm font-medium" htmlFor="register-username">用户名</label>
              <Input id="register-username" value={form.username} onChange={(event) => updateField('username', event.target.value)} autoComplete="username" maxLength={50} placeholder="设置用户名" disabled={isSubmitting} />
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium" htmlFor="register-password">密码</label>
              <div className="relative">
                <Input id="register-password" type={showPassword ? 'text' : 'password'} value={form.password} onChange={(event) => updateField('password', event.target.value)} autoComplete="new-password" placeholder="设置登录密码" disabled={isSubmitting} className="pr-12" />
                <button type="button" className="absolute right-1 top-1 flex min-h-9 min-w-9 items-center justify-center rounded-md text-muted-foreground transition-colors hover:bg-accent hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring" onClick={() => setShowPassword((visible) => !visible)} aria-label={showPassword ? '隐藏密码' : '显示密码'}>
                  {showPassword ? <EyeOff aria-hidden="true" /> : <Eye aria-hidden="true" />}
                </button>
              </div>
              <p className="text-xs text-muted-foreground">密码最多 72 个 UTF-8 字节。</p>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-2">
                <label className="text-sm font-medium" htmlFor="register-email">邮箱 <span className="font-normal text-muted-foreground">（可选）</span></label>
                <Input id="register-email" type="email" value={form.email} onChange={(event) => updateField('email', event.target.value)} autoComplete="email" maxLength={255} placeholder="name@example.com" disabled={isSubmitting} />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium" htmlFor="register-nickname">昵称 <span className="font-normal text-muted-foreground">（可选）</span></label>
                <Input id="register-nickname" value={form.nickname} onChange={(event) => updateField('nickname', event.target.value)} autoComplete="nickname" maxLength={100} placeholder="显示名称" disabled={isSubmitting} />
              </div>
            </div>
            {error && <p className="rounded-md border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive" role="alert">{error}</p>}
            <Button className="min-h-11 w-full" type="submit" disabled={isSubmitting}>
              {isSubmitting && <LoaderCircle className="animate-spin" aria-hidden="true" />}
              {isSubmitting ? '创建中…' : '创建账号'}
            </Button>
          </form>
        )}
        {!success && <p className="mt-6 text-center text-sm text-muted-foreground">已有账号？{' '}<Link className="font-medium text-primary underline-offset-4 hover:underline" to="/login">返回登录</Link></p>}
      </CardContent>
    </Card>
  )
}
