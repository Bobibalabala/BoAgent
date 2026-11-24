import { useCallback, useEffect, useReducer, useRef, useState } from 'react'
import { flushSync } from 'react-dom'

import { attachmentService } from './attachment-service'
import type { AttachmentMetadata } from './attachment-service'
import { streamAgentDebug } from './debug-service'
import { DebugProtocolError, initialDebugState } from './debug-types'
export { initialDebugState } from './debug-types'
import type { DebugEventEnvelope, DebugMessage, DebugState } from './debug-types'

const TERMINAL_KINDS = new Set(['turn.completed', 'turn.failed', 'turn.cancelled'])

function textValue(value: unknown) {
  if (typeof value === 'string') return value
  if (value === null || value === undefined) return ''
  try { return JSON.stringify(value, null, 2) } catch { return String(value) }
}

function replaceMessage(messages: DebugMessage[], id: string, update: (message: DebugMessage) => DebugMessage) {
  return messages.map((message) => message.id === id ? update(message) : message)
}

function insertMessageAtEnd(messages: DebugMessage[], message: DebugMessage) {
  return [...messages, message]
}

function assistantMessageId(turnId: string, messageId: string) {
  return `assistant:${turnId}:${messageId}`
}

function normalizeFirstAssistantDelta(messages: DebugMessage[], turnId: string, delta: string) {
  if (!delta) return delta
  const previousAssistant = [...messages].reverse().find(
    (message) => message.kind === 'assistant' && message.turnId !== turnId && message.status === 'completed' && message.content,
  )
  if (previousAssistant?.kind === 'assistant' && delta.startsWith(previousAssistant.content)) {
    return delta.slice(previousAssistant.content.length)
  }
  return delta
}

function toolMessageId(turnId: string, callId: string) {
  return `tool-call:${turnId}:${callId}`
}

function sameTurn(message: DebugMessage, turnId: string) {
  return message.kind !== 'human' && message.turnId === turnId
}

function findToolCard(messages: DebugMessage[], turnId: string, callId: string | undefined) {
  if (!callId) return undefined
  return messages.find((message) => sameTurn(message, turnId) && message.kind === 'tool-call' && message.callId === callId)
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null
}

function imageBlocks(value: unknown): Array<Record<string, unknown>> {
  let parsed = value
  if (typeof parsed === 'string') {
    try { parsed = JSON.parse(parsed) } catch { return [] }
  }
  const values = Array.isArray(parsed) ? parsed : [parsed]
  return values.filter((item): item is Record<string, unknown> => isRecord(item) && item.type === 'image' && typeof item.asset_id === 'string')
}

function restoreDebugMessages(turns: unknown, sessionId: string): DebugMessage[] {
  if (!Array.isArray(turns)) return []
  const messages: DebugMessage[] = []
  for (const value of turns) {
    if (!isRecord(value)) continue
    const turnId = typeof value.turn_id === 'string' ? value.turn_id : `restored:${messages.length}`
    const query = isRecord(value.query) && Array.isArray(value.query.blocks) ? value.query.blocks : []
    const content = query.flatMap((block: unknown) => isRecord(block) && block.type === 'text' && typeof block.text === 'string' ? [block.text] : []).join('')
    const rawAttachments = Array.isArray(value.attachments) ? value.attachments : []
    const attachments: AttachmentMetadata[] = rawAttachments.flatMap((item: unknown) => {
      if (!isRecord(item) || typeof item.file_id !== 'string' || typeof item.session_id !== 'string' || typeof item.filename !== 'string' || typeof item.mime_type !== 'string' || typeof item.size !== 'number') return []
      return [{ file_id: item.file_id, session_id: item.session_id, filename: item.filename, mime_type: item.mime_type, size: item.size }]
    })
    messages.push({ id: `human:${turnId}`, kind: 'human', content, attachments })
    const answer = isRecord(value.answer) && Array.isArray(value.answer.blocks) ? value.answer.blocks : []
    const answerText = answer.flatMap((block: unknown) => isRecord(block) && block.type === 'text' && typeof block.text === 'string' ? [block.text] : []).join('')
    if (answerText) messages.push({ id: `assistant:${turnId}`, kind: 'assistant', turnId, content: answerText, status: 'completed' })
    answer.forEach((block: unknown, blockIndex: number) => {
      if (!isRecord(block) || block.type !== 'image' || typeof block.asset_id !== 'string') return
      messages.push({
        id: `image:${turnId}:${block.asset_id}:${blockIndex}`,
        kind: 'image',
        turnId,
        sessionId,
        assetId: block.asset_id,
        filename: typeof block.filename === 'string' ? block.filename : 'generated.png',
        mimeType: typeof block.mime_type === 'string' ? block.mime_type : 'image/png',
      })
    })
  }
  return messages
}

export function applyDebugEvent(state: DebugState, event: DebugEventEnvelope): DebugState {
  const data = event.data ?? {}
  let messages = state.messages
  let usage = state.usage
  const messageId = String(data.message_id ?? `message-${event.turn_id}`)
  const assistantId = assistantMessageId(event.turn_id, messageId)
  const turnId = event.turn_id
  switch (event.kind) {
    case 'turn.started':
      return { ...state, sessionId: state.sessionId ?? event.session_id, turnId: event.turn_id, isRunning: true, error: null }
    case 'message.started':
      break
    case 'message.delta': {
      const delta = data.content_delta ?? ''
      const reasoning = data.reasoning_delta ?? ''
      const toolCallDeltas = data.tool_call_deltas ?? []
      if (toolCallDeltas.length > 0) {
        for (const toolDelta of toolCallDeltas) {
          const callId = toolDelta.call_id ?? toolDelta.id
          if (!callId) continue
          const name = toolDelta.name
          const argumentsText = textValue(toolDelta.arguments_delta ?? toolDelta.args)
          const existing = findToolCard(messages, turnId, callId)
          if (existing?.kind === 'tool-call') {
            messages = replaceMessage(messages, existing.id, (message) => message.kind === 'tool-call' ? {
              ...message,
              messageId: message.messageId ?? messageId,
              index: message.index ?? toolDelta.index,
              name: message.name ?? name,
              argumentsText: message.argumentsText + argumentsText,
              status: 'streaming',
            } : message)
          } else {
            messages = insertMessageAtEnd(messages, {
              id: toolMessageId(turnId, callId),
              kind: 'tool-call',
              turnId,
              messageId,
              callId,
              index: toolDelta.index,
              name,
              argumentsText,
              status: 'streaming',
            })
          }
        }
        if (reasoning) {
          const reasoningId = `${assistantId}:reasoning`
          if (messages.some((message) => message.id === reasoningId)) messages = replaceMessage(messages, reasoningId, (message) => message.kind === 'reasoning' ? { ...message, content: message.content + reasoning } : message)
          else {
            const assistantIndex = messages.findIndex((message) => message.id === assistantId)
            const insertIndex = assistantIndex >= 0 ? assistantIndex : messages.length
            messages = [...messages.slice(0, insertIndex), { id: reasoningId, kind: 'reasoning', turnId, content: reasoning, collapsed: true }, ...messages.slice(insertIndex)]
          }
        }
        break
      }
      const normalizedDelta = !messages.some((message) => message.id === assistantId)
        ? normalizeFirstAssistantDelta(messages, turnId, String(delta))
        : String(delta)
      if (normalizedDelta && !messages.some((message) => message.id === assistantId)) messages = [...messages, { id: assistantId, kind: 'assistant', messageId, turnId, content: '', status: 'streaming' }]
      if (normalizedDelta) messages = replaceMessage(messages, assistantId, (message) => message.kind === 'assistant' ? { ...message, content: message.content + normalizedDelta, status: 'streaming' } : message)
      if (reasoning) {
        const reasoningId = `${assistantId}:reasoning`
        if (messages.some((message) => message.id === reasoningId)) messages = replaceMessage(messages, reasoningId, (message) => message.kind === 'reasoning' ? { ...message, content: message.content + reasoning } : message)
        else {
          const assistantIndex = messages.findIndex((message) => message.id === assistantId)
          const insertIndex = assistantIndex >= 0 ? assistantIndex : messages.length
          messages = [...messages.slice(0, insertIndex), { id: reasoningId, kind: 'reasoning', turnId, content: reasoning, collapsed: true }, ...messages.slice(insertIndex)]
        }
      }
      break
    }
    case 'message.completed': {
      const blocks = Array.isArray(data.blocks) ? data.blocks : []
      blocks.forEach((block: unknown, blockIndex: number) => {
        if (!isRecord(block) || block.type !== 'image' || typeof block.asset_id !== 'string') return
        if (messages.some((message) => message.kind === 'image' && message.assetId === block.asset_id && message.turnId === turnId)) return
        messages = insertMessageAtEnd(messages, {
          id: `image:${turnId}:${block.asset_id}:${blockIndex}`,
          kind: 'image',
          turnId,
          sessionId: event.session_id,
          assetId: block.asset_id,
          filename: typeof block.filename === 'string' ? block.filename : 'generated.png',
          mimeType: typeof block.mime_type === 'string' ? block.mime_type : 'image/png',
        })
      })
      const existing = messages.find((message) => message.id === assistantId)
      const content = existing?.kind === 'assistant' ? existing.content : textValue(data.content)
      if (!content) break
      if (!existing) messages = [...messages, { id: assistantId, kind: 'assistant', messageId: assistantId, turnId, content, finishReason: data.finish_reason, status: 'completed' }]
      else messages = replaceMessage(messages, assistantId, (message) => message.kind === 'assistant' ? { ...message, content: message.content || content, finishReason: data.finish_reason, status: 'completed' } : message)
      break
    }
    case 'usage':
      usage = { input_tokens: data.input_tokens, output_tokens: data.output_tokens, total_tokens: data.total_tokens, reasoning_tokens: data.reasoning_tokens, final: data.final }
      break
    case 'tool.call.started': {
      const rawCallId = data.tool_call_id ?? data.call_id
      const callId = typeof rawCallId === 'string' && rawCallId ? rawCallId : undefined
      if (!callId) break
      const existing = findToolCard(messages, turnId, callId)
      if (existing?.kind === 'tool-call') {
        messages = replaceMessage(messages, existing.id, (message) => message.kind === 'tool-call' ? {
          ...message,
          name: message.name ?? (typeof data.name === 'string' ? data.name : undefined),
          argumentsText: message.argumentsText || textValue(data.input),
          status: 'running',
        } : message)
      }
      break
    }
    case 'tool.call.delta': {
      const rawCallId = data.tool_call_id ?? data.call_id
      const callId = typeof rawCallId === 'string' && rawCallId ? rawCallId : undefined
      if (!callId) break
      const delta = String(data.arguments_delta ?? '')
      const name = typeof data.name === 'string' ? data.name : undefined
      const existing = findToolCard(messages, turnId, callId)
      if (existing?.kind === 'tool-call') {
        messages = replaceMessage(messages, existing.id, (message) => message.kind === 'tool-call' ? {
          ...message,
          messageId: message.messageId ?? messageId,
          index: message.index ?? data.index,
          name: message.name ?? name,
          argumentsText: message.argumentsText + delta,
          status: 'streaming',
        } : message)
      } else {
        messages = insertMessageAtEnd(messages, {
          id: toolMessageId(turnId, callId),
          kind: 'tool-call',
          turnId,
          messageId,
          callId,
          index: data.index,
          name,
          argumentsText: delta,
          status: 'streaming',
        })
      }
      break
    }
    case 'tool.message': {
      const toolMessage = data.message
      const rawCallId = data.tool_call_id ?? data.call_id ?? toolMessage?.tool_call_id
      const callId = typeof rawCallId === 'string' && rawCallId ? rawCallId : undefined
      if (!callId) break
      const name = typeof data.name === 'string' ? data.name : toolMessage?.name ?? undefined
      const contentValue = toolMessage?.content ?? data.content ?? data.output
      const content = textValue(contentValue)
      const status = data.status === 'failed' ? 'failed' : 'completed'
      imageBlocks(contentValue).forEach((block, blockIndex) => {
        if (messages.some((message) => message.kind === 'image' && message.assetId === block.asset_id && message.turnId === turnId)) return
        messages = insertMessageAtEnd(messages, {
          id: `image:${turnId}:${block.asset_id}:${blockIndex}`,
          kind: 'image',
          turnId,
          sessionId: event.session_id,
          assetId: String(block.asset_id),
          filename: typeof block.filename === 'string' ? block.filename : 'generated.png',
          mimeType: typeof block.mime_type === 'string' ? block.mime_type : 'image/png',
        })
      })
      const existing = findToolCard(messages, turnId, callId)
      if (existing?.kind === 'tool-call') {
        messages = replaceMessage(messages, existing.id, (message) => message.kind === 'tool-call' ? {
          ...message,
          name: message.name ?? name,
          result: content,
          status,
        } : message)
      } else {
        messages = insertMessageAtEnd(messages, {
          id: toolMessageId(turnId, callId),
          kind: 'tool-call',
          turnId,
          callId,
          name,
          argumentsText: '',
          result: content,
          status,
        })
      }
      break
    }
    case 'turn.failed':
      messages = [...messages, { id: `status:${event.event_id}`, kind: 'status', turnId, status: 'failed', content: textValue(data.message_text ?? data.message ?? 'Agent 执行失败') }]
      break
    case 'turn.cancelled':
      messages = [...messages, { id: `status:${event.event_id}`, kind: 'status', turnId, status: 'cancelled', content: '运行已取消' }]
      break
  }
  return { ...state, messages, usage, sessionId: state.sessionId ?? event.session_id, turnId: state.turnId ?? event.turn_id, isRunning: TERMINAL_KINDS.has(event.kind) ? false : state.isRunning, error: event.kind === 'turn.failed' ? textValue(data.message_text ?? data.message ?? 'Agent 执行失败') : state.error }
}

type DebugAction = { type: 'reset' } | { type: 'restore'; sessionId: string; messages: DebugMessage[] } | { type: 'human'; content: string; attachments?: AttachmentMetadata[] } | { type: 'event'; event: DebugEventEnvelope } | { type: 'error'; message: string } | { type: 'running'; value: boolean } | { type: 'session'; sessionId: string }

const reducer = (state: DebugState, action: DebugAction): DebugState => {
  if (action.type === 'reset') return initialDebugState
  if (action.type === 'restore') return { ...initialDebugState, sessionId: action.sessionId, messages: action.messages }
  if (action.type === 'session') return { ...state, sessionId: action.sessionId }
  if (action.type === 'human') return { ...state, messages: [...state.messages, { id: `human:${Date.now()}`, kind: 'human', content: action.content, attachments: action.attachments }] }
  if (action.type === 'error') return { ...state, error: action.message, isRunning: false }
  if (action.type === 'running') return { ...state, isRunning: action.value, error: action.value ? null : state.error }
  return applyDebugEvent(state, action.event)
}

export function useDebugSession(agentId: string | undefined, token: string | null, enabled = true) {
  const [state, dispatch] = useReducer(reducer, initialDebugState)
  const [input, setInput] = useState('')
  const [attachments, setAttachments] = useState<Array<{
    localId: string
    file: File
    metadata?: AttachmentMetadata
    error?: string
    isUploading: boolean
  }>>([])
  const abortRef = useRef<AbortController | null>(null)
  const identityRef = useRef<{ sessionId: string; turnId: string } | null>(null)
  useEffect(() => {
    if (!enabled || !agentId || !token) return
    const key = `boagent:debug-session:${agentId}`
    const sessionId = sessionStorage.getItem(key)
    if (!sessionId) return
    let active = true
    void fetch(`/api/v1/agents/${encodeURIComponent(agentId)}/debug-sessions/${encodeURIComponent(sessionId)}`, {
      headers: { Authorization: `Bearer ${token}` },
    }).then(async (response) => {
      if (!response.ok) throw new Error('调试历史不可用')
      const envelope: unknown = await response.json()
      if (!isRecord(envelope) || !isRecord(envelope.data) || typeof envelope.data.session_id !== 'string') throw new Error('调试历史响应无效')
      if (active) dispatch({ type: 'restore', sessionId: envelope.data.session_id, messages: restoreDebugMessages(envelope.data.turns, envelope.data.session_id) })
    }).catch(() => {
      if (active) sessionStorage.removeItem(key)
    })
    return () => { active = false }
  }, [agentId, enabled, token])
  useEffect(() => {
    if (agentId && state.sessionId) sessionStorage.setItem(`boagent:debug-session:${agentId}`, state.sessionId)
  }, [agentId, state.sessionId])

  const addAttachments = useCallback(async (files: File[]) => {
    if (!agentId || !token || !enabled || state.isRunning) return
    const selected = files.slice(0, Math.max(0, 5 - attachments.length))
    const localIds = selected.map((file) => `${Date.now()}:${Math.random()}:${file.name}`)
    setAttachments((current) => [...current, ...selected.map((file, index) => ({
      localId: localIds[index],
      file,
      isUploading: true,
    }))])
    let sessionId = state.sessionId
    for (let index = 0; index < selected.length; index += 1) {
      try {
        const metadata = await attachmentService.upload(
          agentId,
          selected[index],
          token,
          sessionId ?? undefined,
          'debug',
        )
        sessionId = metadata.session_id
        dispatch({ type: 'session', sessionId })
        setAttachments((current) => current.map((item) => item.localId === localIds[index]
          ? { ...item, metadata, isUploading: false }
          : item))
      } catch (error) {
        setAttachments((current) => current.map((item) => item.localId === localIds[index]
          ? { ...item, error: error instanceof Error ? error.message : '附件上传失败', isUploading: false }
          : item))
      }
    }
  }, [agentId, attachments.length, enabled, state.isRunning, state.sessionId, token])

  const removeAttachment = useCallback((localId: string) => {
    setAttachments((current) => current.filter((item) => item.localId !== localId))
  }, [])

  const sendMessage = useCallback(async () => {
    const message = input.trim()
    const ready = attachments.every((item) => item.metadata && !item.error && !item.isUploading)
    if (!agentId || !token || !enabled || (!message && !attachments.length) || !ready || state.isRunning) return false
    const controller = new AbortController()
    abortRef.current = controller
    const metadata = attachments.flatMap((item) => item.metadata ? [item.metadata] : [])
    dispatch({ type: 'human', content: message, attachments: metadata })
    dispatch({ type: 'running', value: true })
    setInput('')
    identityRef.current = null
    const seenEvents = new Set<string>()
    const blocks = [
      ...(message ? [{ type: 'text' as const, text: message }] : []),
      ...metadata.map((item) => ({
        type: item.mime_type.startsWith('image/') ? 'image' as const : 'file' as const,
        file_id: item.file_id,
      })),
    ]
    try {
      await streamAgentDebug({
        agentId,
        token,
        request: { blocks, ...(state.sessionId ? { session_id: state.sessionId } : {}) },
        signal: controller.signal,
        onEvent: (event) => {
          const identity = identityRef.current
          if (identity && (identity.sessionId !== event.session_id || identity.turnId !== event.turn_id)) throw new DebugProtocolError()
          const eventKey = `${event.turn_id}:${event.event_id || event.event_seq}`
          if (seenEvents.has(eventKey)) return
          seenEvents.add(eventKey)
          identityRef.current = identity ?? { sessionId: event.session_id, turnId: event.turn_id }
          flushSync(() => dispatch({ type: 'event', event }))
        },
      })
      dispatch({ type: 'running', value: false })
      setAttachments([])
    } catch (error) {
      if (!controller.signal.aborted) dispatch({ type: 'error', message: error instanceof Error ? error.message : '调试请求失败，请稍后重试' })
      else dispatch({ type: 'running', value: false })
    } finally { if (abortRef.current === controller) abortRef.current = null }
    return true
  }, [agentId, attachments, enabled, input, state.isRunning, state.sessionId, token])

  const cancel = useCallback(() => { abortRef.current?.abort(); abortRef.current = null; dispatch({ type: 'running', value: false }) }, [])
  const clear = useCallback(async () => {
    cancel()
    if (agentId && token && state.sessionId) {
      const response = await fetch(`/api/v1/agents/${encodeURIComponent(agentId)}/debug-sessions/${encodeURIComponent(state.sessionId)}`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${token}` },
      })
      if (!response.ok) throw new Error('无法重置调试会话')
      sessionStorage.removeItem(`boagent:debug-session:${agentId}`)
    }
    dispatch({ type: 'reset' })
    setInput('')
    setAttachments([])
    identityRef.current = null
  }, [agentId, cancel, state.sessionId, token])
  useEffect(() => () => abortRef.current?.abort(), [])
  return { ...state, input, setInput, attachments, addAttachments, removeAttachment, sendMessage, cancel, clear }
}
