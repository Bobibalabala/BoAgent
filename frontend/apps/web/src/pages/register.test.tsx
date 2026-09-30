import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'

import { RegisterPage } from '@/pages/register'

vi.mock('@/shared/services/auth', () => ({
  authService: {
    register: vi.fn(),
  },
}))

describe('RegisterPage', () => {
  it('validates required fields and password byte length', async () => {
    render(<MemoryRouter><RegisterPage /></MemoryRouter>)
    fireEvent.click(screen.getByRole('button', { name: '创建账号' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('请输入用户名和密码')

    fireEvent.change(screen.getByLabelText('用户名'), { target: { value: 'alice' } })
    fireEvent.change(screen.getByLabelText('密码'), { target: { value: 'a'.repeat(73) } })
    fireEvent.click(screen.getByRole('button', { name: '创建账号' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('密码不能超过 72 个 UTF-8 字节')
  })

  it('shows success without creating an access token', async () => {
    const { authService } = await import('@/shared/services/auth')
    vi.mocked(authService.register).mockResolvedValue({
      user: { user_id: 'user-1', username: 'alice', email: null, nickname: 'alice', role: 'user', status: 1 },
    })
    render(<MemoryRouter><RegisterPage /></MemoryRouter>)
    fireEvent.change(screen.getByLabelText('用户名'), { target: { value: 'alice' } })
    fireEvent.change(screen.getByLabelText('密码'), { target: { value: 'secret' } })
    fireEvent.click(screen.getByRole('button', { name: '创建账号' }))

    await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent('注册成功'))
    expect(localStorage.getItem('boagent.access_token')).toBeNull()
  })
})
