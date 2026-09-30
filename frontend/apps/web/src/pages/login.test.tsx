import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'

import { LoginPage } from '@/pages/login'
import { useAuthStore } from '@/shared/stores/auth'

vi.mock('@/shared/services/auth', () => ({
  authService: {
    login: vi.fn(),
  },
}))

function renderLogin() {
  return render(
    <MemoryRouter>
      <LoginPage />
    </MemoryRouter>,
  )
}

describe('LoginPage', () => {
  it('validates required fields before submitting', async () => {
    renderLogin()
    fireEvent.click(screen.getByRole('button', { name: '登录' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('请输入用户名和密码')
  })

  it('logs in and stores the returned session', async () => {
    const { authService } = await import('@/shared/services/auth')
    vi.mocked(authService.login).mockResolvedValue({
      access_token: 'token',
      token_type: 'bearer',
      user: { user_id: 'user-1', username: 'alice', email: null, nickname: 'alice', role: 'user', status: 1 },
    })
    renderLogin()
    fireEvent.change(screen.getByLabelText('用户名'), { target: { value: 'alice' } })
    fireEvent.change(screen.getByLabelText('密码'), { target: { value: 'secret' } })
    fireEvent.click(screen.getByRole('button', { name: '登录' }))

    await waitFor(() => expect(useAuthStore.getState().accessToken).toBe('token'))
    expect(authService.login).toHaveBeenCalledWith({ username: 'alice', password: 'secret' })
  })
})
