import { describe, expect, it, vi } from 'vitest'

import { ACCESS_TOKEN_KEY } from '@/shared/types/auth'
import { useAuthStore } from '@/shared/stores/auth'

vi.mock('@/shared/services/auth', () => ({
  authService: {
    getCurrentUser: vi.fn(),
  },
}))

describe('auth store', () => {
  it('persists a token after login and clears it on logout', () => {
    useAuthStore.getState().login({
      access_token: 'token',
      token_type: 'bearer',
      user: { user_id: 'user-1', username: 'alice', email: null, nickname: 'alice', role: 'user', status: 1 },
    })

    expect(localStorage.getItem(ACCESS_TOKEN_KEY)).toBe('token')
    expect(useAuthStore.getState().user?.username).toBe('alice')

    useAuthStore.getState().logout()
    expect(localStorage.getItem(ACCESS_TOKEN_KEY)).toBeNull()
    expect(useAuthStore.getState().user).toBeNull()
  })

  it('restores a valid stored session', async () => {
    const { authService } = await import('@/shared/services/auth')
    vi.mocked(authService.getCurrentUser).mockResolvedValue({
      user_id: 'user-1', username: 'alice', email: null, nickname: 'alice', role: 'user', status: 1,
    })
    localStorage.setItem(ACCESS_TOKEN_KEY, 'stored-token')

    await useAuthStore.getState().restoreSession()

    expect(useAuthStore.getState().accessToken).toBe('stored-token')
    expect(useAuthStore.getState().user?.user_id).toBe('user-1')
  })
})
