import { createSseParser } from './debug-parser'
import type { DebugEventEnvelope } from './debug-types'

export interface PublishedTurnRequest {
  message?: string
  blocks?: Array<{ type: 'text'; text: string } | { type: 'file' | 'image'; file_id: string }>
  session_id?: string
  turn_id?: string
  version: 'published'
}

export interface PublishedStreamOptions {
  agentId: string
  token: string
  request: PublishedTurnRequest
  signal?: AbortSignal
  onEvent: (event: DebugEventEnvelope) => void
}

export class PublishedStreamError extends Error {
  readonly status?: number
  readonly code?: number

  constructor(message = '正式对话请求失败，请稍后重试', status?: number, code?: number) {
    super(message)
    this.name = 'PublishedStreamError'
    this.status = status
    this.code = code
  }
}

function messageForResponse(response: Response, payload: unknown) {
  if (response.status === 401) return '登录状态已失效，请重新登录'
  if (response.status === 403) return '你没有权限调用这个 Agent'
  if (response.status === 404) return 'Agent 不存在或不可访问'
  if (response.status === 409) {
    const code = typeof payload === 'object' && payload !== null && 'code' in payload ? payload.code : undefined
    if (code === 40911) return 'Agent 已禁用，暂时无法调用'
    if (code === 40912) return 'Agent 尚未发布，暂时无法调用'
    return 'Agent 当前不可调用，请检查发布状态'
  }
  if (response.status >= 500) return '服务暂时不可用，请稍后重试'
  return '正式对话请求失败，请检查输入后重试'
}

async function readErrorPayload(response: Response) {
  try {
    return await response.clone().json() as unknown
  } catch {
    return null
  }
}

export async function streamAgentPublished({ agentId, token, request, signal, onEvent }: PublishedStreamOptions) {
  let response: Response
  try {
    response = await fetch(`/api/v1/agents/${encodeURIComponent(agentId)}/turn/stream`, {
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
    throw new PublishedStreamError('无法连接服务，请稍后重试')
  }

  if (!response.ok) {
    const payload = await readErrorPayload(response)
    const details = typeof payload === 'object' && payload !== null && 'data' in payload
      ? (payload as { data?: { code?: number } }).data
      : undefined
    const code = details?.code
    throw new PublishedStreamError(messageForResponse(response, payload), response.status, code)
  }
  if (!response.body) throw new PublishedStreamError('服务未返回可读取的事件流')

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
