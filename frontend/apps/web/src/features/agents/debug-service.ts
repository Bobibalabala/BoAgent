import { createSseParser } from './debug-parser'
import type { DebugEventEnvelope, DebugRequest } from './debug-types'

export class DebugRequestError extends Error {
  constructor(message = '调试请求失败，请稍后重试') {
    super(message)
    this.name = 'DebugRequestError'
  }
}

export interface DebugStreamOptions {
  agentId: string
  token: string
  request: DebugRequest
  signal?: AbortSignal
  onEvent: (event: DebugEventEnvelope) => void
}

export async function streamAgentDebug({ agentId, token, request, signal, onEvent }: DebugStreamOptions) {
  let response: Response
  try {
    response = await fetch(`/api/v1/agents/${encodeURIComponent(agentId)}/turn/debug`, {
      method: 'POST',
      headers: {
        Accept: 'text/event-stream',
        Authorization: `Bearer ${token}`,
        'Cache-Control': 'no-cache',
        'Content-Type': 'application/json',
      },
      cache: 'no-store',
      body: JSON.stringify(request),
      signal,
    })
  } catch (error) {
    if (signal?.aborted) throw error
    throw new DebugRequestError()
  }

  if (!response.ok) throw new DebugRequestError('调试请求失败，请检查 Agent 配置')
  if (!response.body) throw new DebugRequestError('调试服务未返回可读取的事件流')

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  const parser = createSseParser(onEvent)

  try {
    while (true) {
      const result = await reader.read()
      if (result.done) break
      await parser.push(decoder.decode(result.value, { stream: true }))
    }
    await parser.push(decoder.decode())
    await parser.flush()
  } finally {
    reader.releaseLock()
  }
}
