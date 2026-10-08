import { afterEach, describe, expect, it, vi } from 'vitest'

import { streamAgentPublished } from './stream-service'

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

describe('streamAgentPublished', () => {
  it('posts a published request and consumes SSE events', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(streamResponse([`data: ${JSON.stringify(event)}\n`, '\n']))
    const received: typeof event[] = []

    await streamAgentPublished({ agentId: 'agent/1', token: 'token', request: { message: 'hello', version: 'published' }, onEvent: (value) => received.push(value as typeof event) })

    expect(fetchMock).toHaveBeenCalledWith('/api/v1/agents/agent%2F1/turn/stream', expect.objectContaining({ method: 'POST', body: JSON.stringify({ message: 'hello', version: 'published' }) }))
    const headers = fetchMock.mock.calls[0]?.[1]?.headers as Record<string, string>
    expect(headers.Authorization).toBe('Bearer token')
    expect(received).toEqual([event])
  })

  it('passes a temporary session id on later requests', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(streamResponse([]))

    await streamAgentPublished({ agentId: 'agent-1', token: 'token', request: { message: 'next', session_id: 'server-session', version: 'published' }, onEvent: () => undefined })

    expect(JSON.parse(String(fetchMock.mock.calls[0]?.[1]?.body))).toEqual({ message: 'next', session_id: 'server-session', version: 'published' })
  })

  it('maps unavailable published agents to a safe message', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ code: 40911, message: 'agent is disabled' }), { status: 409 }))

    await expect(streamAgentPublished({ agentId: 'agent-1', token: 'token', request: { message: 'hello', version: 'published' }, onEvent: () => undefined })).rejects.toThrow('Agent 已禁用')
  })

  it('rejects an unavailable stream body', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(null, { status: 200 }))

    await expect(streamAgentPublished({ agentId: 'agent-1', token: 'token', request: { message: 'hello', version: 'published' }, onEvent: () => undefined })).rejects.toThrow('未返回可读取的事件流')
  })
})
