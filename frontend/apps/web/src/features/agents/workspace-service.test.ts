import { afterEach, describe, expect, it, vi } from 'vitest'

import { api } from '@/shared/utils/api'

import { workspaceService } from './workspace-service'

vi.mock('@/shared/utils/api', () => ({ api: { baseURL: '/api/v1', get: vi.fn() } }))

afterEach(() => vi.restoreAllMocks())

describe('workspaceService', () => {
  it('lists debug files using the server-issued session id', async () => {
    vi.mocked(api.get).mockResolvedValue({ files: [] })
    await workspaceService.listDebug('agent/one', 'debug.session', 'token')
    expect(api.get).toHaveBeenCalledWith('/agents/agent%2Fone/debug-sessions/debug.session/workspace/files', 'token')
  })

  it('loads authenticated published file content with an encoded path', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('text'))
    await workspaceService.loadPublished('session/one', 'reports/final report.md', 'token')
    expect(fetchMock).toHaveBeenCalledWith('/api/v1/sessions/session%2Fone/workspace/files/content?path=reports%2Ffinal+report.md', {
      headers: { Authorization: 'Bearer token' },
    })
  })

  it('requests downloaded content with the download flag', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('binary'))
    await workspaceService.downloadDebug('agent-1', 'debug-1', 'out.csv', 'token')
    expect(fetchMock.mock.calls[0]?.[0]).toContain('download=true')
  })
})
