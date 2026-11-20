import { act, renderHook } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { attachmentService } from './attachment-service'
import { streamAgentPublished } from './stream-service'
import { usePublishedSession } from './usePublishedSession'

vi.mock('./attachment-service', () => ({
  attachmentService: { upload: vi.fn() },
}))

vi.mock('./stream-service', () => ({
  streamAgentPublished: vi.fn(),
}))

describe('usePublishedSession attachments', () => {
  afterEach(() => vi.restoreAllMocks())

  it('reuses the server session ID for sequential uploads and submits ordered blocks', async () => {
    vi.mocked(attachmentService.upload)
      .mockResolvedValueOnce({ file_id: 'file.1', session_id: 'session.server', filename: 'a.txt', mime_type: 'text/plain', size: 1 })
      .mockResolvedValueOnce({ file_id: 'file.2', session_id: 'session.server', filename: 'b.txt', mime_type: 'text/plain', size: 1 })
    vi.mocked(streamAgentPublished).mockResolvedValue(undefined)
    const { result } = renderHook(() => usePublishedSession('agent.1', 'token'))

    await act(async () => {
      await result.current.addAttachments([
        new File(['a'], 'a.txt', { type: 'text/plain' }),
        new File(['b'], 'b.txt', { type: 'text/plain' }),
      ])
    })
    act(() => result.current.setInput('question'))
    await act(async () => { await result.current.sendMessage() })

    expect(attachmentService.upload).toHaveBeenNthCalledWith(1, 'agent.1', expect.any(File), 'token', undefined)
    expect(attachmentService.upload).toHaveBeenNthCalledWith(2, 'agent.1', expect.any(File), 'token', 'session.server')
    expect(streamAgentPublished).toHaveBeenCalledWith(expect.objectContaining({
      request: {
        blocks: [
          { type: 'text', text: 'question' },
          { type: 'file', file_id: 'file.1' },
          { type: 'file', file_id: 'file.2' },
        ],
        version: 'published',
        session_id: 'session.server',
      },
    }))
  })

  it('allows attachment-only turns after upload succeeds', async () => {
    vi.mocked(attachmentService.upload).mockResolvedValue({
      file_id: 'image.1', session_id: 'session.server', filename: 'image.png', mime_type: 'image/png', size: 1,
    })
    vi.mocked(streamAgentPublished).mockResolvedValue(undefined)
    const { result } = renderHook(() => usePublishedSession('agent.1', 'token'))
    await act(async () => { await result.current.addAttachments([new File(['x'], 'image.png')]) })

    await act(async () => { await result.current.sendMessage() })

    expect(streamAgentPublished).toHaveBeenCalledWith(expect.objectContaining({
      request: expect.objectContaining({
        blocks: [{ type: 'image', file_id: 'image.1' }],
      }),
    }))
  })
})
