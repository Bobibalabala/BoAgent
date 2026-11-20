import { act, renderHook, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { AttachmentMetadata } from './attachment-service'
import { useDebugSession } from './useDebugSession'

const mocks = vi.hoisted(() => ({
  upload: vi.fn(),
  stream: vi.fn(),
}))

vi.mock('./attachment-service', () => ({
  attachmentService: { upload: mocks.upload },
}))

vi.mock('./debug-service', () => ({
  streamAgentDebug: mocks.stream,
}))

function uploaded(fileId: string, sessionId = 'debugsession.1'): AttachmentMetadata {
  return {
    file_id: fileId,
    session_id: sessionId,
    filename: `${fileId}.txt`,
    mime_type: 'text/plain',
    size: 4,
  }
}

describe('useDebugSession attachments', () => {
  afterEach(() => {
    vi.restoreAllMocks()
    mocks.upload.mockReset()
    mocks.stream.mockReset()
    sessionStorage.clear()
  })

  it('uploads at most five attachments and allows removing one before sending', async () => {
    mocks.upload.mockImplementation(async (_agent: string, file: File) => uploaded(file.name))
    mocks.stream.mockResolvedValue(undefined)
    const { result } = renderHook(() => useDebugSession('agent.1', 'token'))

    await act(async () => {
      await result.current.addAttachments(Array.from({ length: 6 }, (_, index) => new File(['data'], `f${index}.txt`)))
    })

    expect(mocks.upload).toHaveBeenCalledTimes(5)
    expect(result.current.attachments).toHaveLength(5)
    const removedId = result.current.attachments[0].localId
    act(() => result.current.removeAttachment(removedId))
    expect(result.current.attachments).toHaveLength(4)
    expect(result.current.attachments.some((item) => item.localId === removedId)).toBe(false)
  })

  it('submits an attachment-only ordered blocks request with the server session ID', async () => {
    mocks.upload.mockResolvedValue(uploaded('file.1'))
    mocks.stream.mockImplementation(async ({ request, onEvent }) => {
      expect(request.blocks).toEqual([{ type: 'file', file_id: 'file.1' }])
      expect(request.session_id).toBe('debugsession.1')
      onEvent({
        event_id: 'turn.1:1',
        turn_id: 'turn.1',
        session_id: 'debugsession.1',
        event_seq: 1,
        kind: 'turn.started',
        data: {},
        timestamp: 'now',
      })
    })
    const { result } = renderHook(() => useDebugSession('agent.1', 'token'))
    await act(async () => { await result.current.addAttachments([new File(['data'], 'file.1.txt')]) })

    await act(async () => { await result.current.sendMessage() })

    expect(result.current.messages[0]).toMatchObject({
      kind: 'human',
      content: '',
      attachments: [uploaded('file.1')],
    })
  })

  it('ignores duplicate stream events so assistant deltas are not repeated', async () => {
    mocks.stream.mockImplementation(async ({ onEvent }) => {
      const event = {
        event_id: 'turn.1:2',
        turn_id: 'turn.1',
        session_id: 'debugsession.1',
        event_seq: 2,
        kind: 'message.delta',
        data: { message_id: 'message.1', content_delta: 'answer' },
        timestamp: 'now',
      }
      onEvent(event)
      onEvent(event)
      onEvent({
        ...event,
        event_id: 'turn.1:3',
        event_seq: 3,
        kind: 'message.completed',
        data: { message_id: 'message.1', content: 'answer', finish_reason: 'stop' },
      })
    })
    const { result } = renderHook(() => useDebugSession('agent.1', 'token'))

    act(() => result.current.setInput('question'))
    await act(async () => { await result.current.sendMessage() })

    expect(result.current.messages.filter((message) => message.kind === 'assistant')).toHaveLength(1)
    expect(result.current.messages.find((message) => message.kind === 'assistant')).toMatchObject({ content: 'answer', status: 'completed' })
  })

  it('keeps an upload failure out of the next turn payload', async () => {
    mocks.upload.mockRejectedValue(new Error('invalid file'))
    const { result } = renderHook(() => useDebugSession('agent.1', 'token'))
    await act(async () => { await result.current.addAttachments([new File(['x'], 'bad.txt')]) })

    expect(result.current.attachments[0].error).toBe('invalid file')
    await act(async () => { await result.current.sendMessage() })
    expect(mocks.stream).not.toHaveBeenCalled()
  })

  it('resets the Redis session and clears the remembered ID', async () => {
    mocks.upload.mockResolvedValue(uploaded('file.1'))
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('{}', { status: 200 }))
    const { result } = renderHook(() => useDebugSession('agent.1', 'token'))
    await act(async () => { await result.current.addAttachments([new File(['x'], 'file.1.txt')]) })

    await act(async () => { await result.current.clear() })

    expect(fetchMock).toHaveBeenCalledWith(
      '/api/v1/agents/agent.1/debug-sessions/debugsession.1',
      { method: 'DELETE', headers: { Authorization: 'Bearer token' } },
    )
    expect(sessionStorage.getItem('boagent:debug-session:agent.1')).toBeNull()
    expect(result.current.sessionId).toBeNull()
  })

  it('restores Redis debug history from the remembered server session', async () => {
    sessionStorage.setItem('boagent:debug-session:agent.1', 'debugsession.saved')
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({
      code: 0,
      message: 'ok',
      data: {
        session_id: 'debugsession.saved',
        turns: [{
          turn_id: 'debugturn.1',
          query: { blocks: [{ type: 'text', text: 'previous question' }] },
          attachments: [],
          answer: { blocks: [{ type: 'text', text: 'previous answer' }] },
        }],
      },
    }), { status: 200, headers: { 'Content-Type': 'application/json' } }))
    const { result } = renderHook(() => useDebugSession('agent.1', 'token'))

    await waitFor(() => expect(result.current.messages).toHaveLength(2))
    expect(result.current.sessionId).toBe('debugsession.saved')
    expect(result.current.messages[0]).toMatchObject({ kind: 'human', content: 'previous question' })
    expect(result.current.messages[1]).toMatchObject({ kind: 'assistant', content: 'previous answer' })
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/v1/agents/agent.1/debug-sessions/debugsession.saved',
      { headers: { Authorization: 'Bearer token' } },
    )
  })
})
