import { beforeEach, describe, expect, it, vi } from 'vitest'

import { api } from '@/shared/utils/api'

import { sessionService } from './services'

vi.mock('@/shared/utils/api', () => ({
  api: {
    get: vi.fn(),
  },
}))

describe('sessionService', () => {
  beforeEach(() => vi.clearAllMocks())

  it('builds a paginated session query with optional filters', async () => {
    vi.mocked(api.get).mockResolvedValue({ items: [], total: 0 })

    await sessionService.list({
      agent_id: 'agent/one',
      created_from: 100,
      created_to: 200,
      page: 2,
      page_size: 20,
    }, 'token')

    expect(api.get).toHaveBeenCalledWith(
      '/sessions?agent_id=agent%2Fone&created_from=100&created_to=200&page=2&page_size=20',
      'token',
    )
  })

  it('encodes session IDs and requests detail pagination', async () => {
    vi.mocked(api.get).mockResolvedValue({ turns: [], turn_total: 0 })

    await sessionService.get('session/one', { page: 3, page_size: 50 }, 'token')

    expect(api.get).toHaveBeenCalledWith('/sessions/session%2Fone?page=3&page_size=50', 'token')
  })
})
