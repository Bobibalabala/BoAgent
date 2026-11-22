import { act, renderHook, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { workspaceService } from './workspace-service'
import { useWorkspaceFiles } from './useWorkspaceFiles'

vi.mock('./workspace-service', () => ({
  workspaceService: {
    listDebug: vi.fn(),
    listPublished: vi.fn(),
    loadDebug: vi.fn(),
    loadPublished: vi.fn(),
    downloadDebug: vi.fn(),
    downloadPublished: vi.fn(),
  },
}))

const file = {
  path: 'reports/result.md',
  name: 'result.md',
  size: 13,
  media_type: 'text/markdown',
  modified_at: 100,
}

describe('useWorkspaceFiles', () => {
  beforeEach(() => vi.clearAllMocks())

  it('stores files returned by the list API', async () => {
    vi.mocked(workspaceService.listDebug).mockResolvedValue({ files: [file] })
    const { result } = renderHook(() => useWorkspaceFiles({
      mode: 'debug',
      agentId: 'agent.1',
      sessionId: 'debugsession.1',
      token: 'token',
    }))

    await waitFor(() => expect(result.current.files).toEqual([file]))
    expect(workspaceService.listDebug).toHaveBeenCalledWith('agent.1', 'debugsession.1', 'token')
  })

  it('loads a selected text file preview', async () => {
    vi.mocked(workspaceService.listPublished).mockResolvedValue({ files: [file] })
    vi.mocked(workspaceService.loadPublished).mockResolvedValue({
      text: vi.fn().mockResolvedValue('# result'),
    } as unknown as Blob)
    const { result } = renderHook(() => useWorkspaceFiles({
      mode: 'published',
      sessionId: 'session.1',
      token: 'token',
    }))
    await waitFor(() => expect(result.current.files).toEqual([file]))

    await act(async () => result.current.select(file))

    expect(workspaceService.loadPublished).toHaveBeenCalledWith('session.1', file.path, 'token')
    await waitFor(() => expect(result.current.previewText).toBe('# result'))
    expect(result.current.selectedPath).toBe(file.path)
  })
})
