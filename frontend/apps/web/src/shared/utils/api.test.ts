import { afterEach, describe, expect, it, vi } from 'vitest'

import { authService } from '@/shared/services/auth'
import { api } from '@/shared/utils/api'

const envelope = <T,>(data: T, code = 0, message = 'ok') =>
  new Response(JSON.stringify({ code, message, request_id: 'req-1', data, timestamp: 'now' }), {
    status: code === 0 ? 200 : code === 40100 ? 401 : 409,
    headers: { 'Content-Type': 'application/json' },
  })

afterEach(() => {
  vi.restoreAllMocks()
})

describe('auth service', () => {
  it('sends login credentials and unwraps the response data', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      envelope({ access_token: 'token', token_type: 'bearer', user: { user_id: 'user-1' } }),
    )

    const result = await authService.login({ username: 'alice', password: 'secret' })

    expect(result.access_token).toBe('token')
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining('/api/v1/users/login'),
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({ username: 'alice', password: 'secret' }),
      }),
    )
  })

  it('adds a bearer token to protected requests', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(envelope({ user_id: 'user-1' }))

    await api.get('/users/me', 'token')

    const headers = fetchMock.mock.calls[0]?.[1]?.headers as Headers
    expect(headers.get('Authorization')).toBe('Bearer token')
  })

  it('maps credential errors without exposing backend internals', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(envelope(null, 40100, 'invalid credentials'))

    await expect(authService.login({ username: 'alice', password: 'wrong' })).rejects.toMatchObject({
      status: 401,
      code: 40100,
      message: '用户名或密码错误',
    })
  })

  it('maps network errors to a retryable api error', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('offline'))

    await expect(api.get('/users/me')).rejects.toMatchObject({
      status: 0,
      message: '无法连接服务，请稍后重试',
    })
  })
})
