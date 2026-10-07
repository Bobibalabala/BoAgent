import { afterEach, describe, expect, it, vi } from 'vitest'

import { streamAgentDebug } from './debug-service'

const event = { schema_version: 1, event_id: 'run-1:1', run_id: 'run-1', session_id: 'session-1', seq: 1, kind: 'run.started', data: {}, timestamp: 'now' }

function streamResponse(chunks: string[]) {
  return new Response(new ReadableStream({
    start(controller) {
      for (const chunk of chunks) controller.enqueue(new TextEncoder().encode(chunk))
      controller.close()
    },
  }), { status: 200, headers: { 'Content-Type': 'text/event-stream' } })
}

afterEach(() => vi.restoreAllMocks())

describe('streamAgentDebug', () => {
  it('posts the message and consumes SSE events', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(streamResponse([`data: ${JSON.stringify(event)}\n`, '\n']))
    const received: typeof event[] = []

    await streamAgentDebug({ agentId: 'agent/1', token: 'token', request: { message: 'hello' }, onEvent: (value) => received.push(value as typeof event) })

    expect(fetchMock).toHaveBeenCalledWith('/api/v1/agents/agent%2F1/turn/debug', expect.objectContaining({ method: 'POST', body: JSON.stringify({ message: 'hello' }) }))
    const headers = fetchMock.mock.calls[0]?.[1]?.headers as Record<string, string>
    expect(headers.Authorization).toBe('Bearer token')
    expect(received).toEqual([event])
  })

  it('passes the server-issued session id without creating one', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(streamResponse([]))
    await streamAgentDebug({ agentId: 'agent-1', token: 'token', request: { message: 'next', session_id: 'server-session' }, onEvent: () => undefined })
    expect(JSON.parse(String(fetchMock.mock.calls[0]?.[1]?.body))).toEqual({ message: 'next', session_id: 'server-session' })
  })

  it('rejects an unavailable stream body', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(null, { status: 200 }))
    await expect(streamAgentDebug({ agentId: 'agent-1', token: 'token', request: { message: 'hello' }, onEvent: () => undefined })).rejects.toThrow('未返回可读取的事件流')
  })
})
