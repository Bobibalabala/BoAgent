import { useCallback, useEffect, useReducer, useRef, useState } from 'react'
import { flushSync } from 'react-dom'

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

function insertToolMessage(messages: DebugMessage[], message: DebugMessage, turnId: string) {
  const assistantIndex = messages.findIndex((item) => item.kind === 'assistant' && item.turnId === turnId)
  if (assistantIndex < 0) return [...messages, message]
  return [...messages.slice(0, assistantIndex), message, ...messages.slice(assistantIndex)]
}
function toolMessageId(turnId: string, callId: string) {
  return `tool-call:${turnId}:${callId}`
}

function sameTurn(message: DebugMessage, turnId: string) {
  return message.kind !== 'human' && message.turnId === turnId
}

function findToolMessage(messages: DebugMessage[], turnId: string, callId: string | undefined, index: number | undefined, name: string | undefined) {
  const turnMessages = messages.filter((message) => sameTurn(message, turnId))
  if (callId) {
    const exact = turnMessages.find((message) => message.kind === 'tool-call' && message.callId === callId)
    if (exact) return exact
  }
  if (index !== undefined) {
    const indexed = turnMessages.find((message) => message.kind === 'tool-call' && message.index === index)
    if (indexed) return indexed
  }
  if (name) {
    const named = turnMessages.filter((message) => message.kind === 'tool-call' && message.name === name)
    if (named.length === 1) return named[0]
  }
  const pending = turnMessages.filter((message) => message.kind === 'tool-call' && (message.status === 'streaming' || message.status === 'running'))
  return !callId && pending.length === 1 ? pending[0] : undefined
}

export function applyDebugEvent(state: DebugState, event: DebugEventEnvelope): DebugState {
  const data = event.data ?? {}
  let messages = state.messages
  let usage = state.usage
  const assistantId = String(data.message_id ?? `assistant-${event.turn_id}`)
  const turnId = event.turn_id
  switch (event.kind) {
    case 'turn.started':
      return { ...state, sessionId: state.sessionId ?? event.session_id, turnId: event.turn_id, isRunning: true, error: null }
    case 'message.started':
      if (!messages.some((message) => message.id === assistantId)) messages = [...messages, { id: assistantId, kind: 'assistant', turnId, content: '', status: 'streaming' }]
      break
    case 'message.delta': {
      const delta = data.content_delta ?? ''
      const reasoning = data.reasoning_delta ?? ''
      if (!messages.some((message) => message.id === assistantId)) messages = [...messages, { id: assistantId, kind: 'assistant', turnId, content: '', status: 'streaming' }]
      if (delta) messages = replaceMessage(messages, assistantId, (message) => message.kind === 'assistant' ? { ...message, content: message.content + delta, status: 'streaming' } : message)
      if (reasoning) {
        const reasoningId = `${assistantId}:reasoning`
        if (messages.some((message) => message.id === reasoningId)) messages = replaceMessage(messages, reasoningId, (message) => message.kind === 'reasoning' ? { ...message, content: message.content + reasoning } : message)
        else { const index = messages.findIndex((message) => message.id === assistantId); messages = [...messages.slice(0, index), { id: reasoningId, kind: 'reasoning', turnId, content: reasoning, collapsed: true }, ...messages.slice(index)] }
      }
      break
    }
    case 'message.completed':
      if (!messages.some((message) => message.id === assistantId)) messages = [...messages, { id: assistantId, kind: 'assistant', turnId, content: textValue(data.content), finishReason: data.finish_reason, status: 'completed' }]
      else messages = replaceMessage(messages, assistantId, (message) => message.kind === 'assistant' ? { ...message, content: message.content || textValue(data.content), finishReason: data.finish_reason, status: 'completed' } : message)
      break
    case 'usage':
      usage = { input_tokens: data.input_tokens, output_tokens: data.output_tokens, total_tokens: data.total_tokens, reasoning_tokens: data.reasoning_tokens, final: data.final }
      break
    case 'tool.call.delta': {
      const callId = String(data.tool_call_id ?? data.call_id ?? `${event.turn_id}:${data.index ?? 0}`)
      const delta = String(data.arguments_delta ?? '')
      const name = typeof data.name === 'string' ? data.name : undefined
      const matched = findToolMessage(messages, turnId, callId, data.index, name)
      const id = matched?.id ?? toolMessageId(turnId, callId)
      const existing = matched ?? messages.find((message) => message.id === id)
      if (existing?.kind === 'tool-call') {
        messages = replaceMessage(messages, existing.id, (message) => message.kind === 'tool-call' ? {
          ...message,
          callId,
          name: message.name ?? name,
          index: data.index,
          argumentsText: message.argumentsText + delta,
          status: 'streaming',
        } : message)
      } else {
        messages = insertToolMessage(messages, {
          id,
          kind: 'tool-call',
          turnId,
          callId,
          name,
          index: data.index,
          argumentsText: delta,
          status: 'streaming',
        }, turnId)
      }
      break
    }
    case 'tool.call.completed': {
      const callId = String(data.tool_call_id ?? data.call_id ?? `${event.turn_id}:${data.index ?? 0}`)
      const name = typeof data.name === 'string' ? data.name : undefined
      const matched = findToolMessage(messages, turnId, callId, data.index, name)
      const id = matched?.id ?? toolMessageId(turnId, callId)
      if (matched?.kind === 'tool-call') {
        messages = replaceMessage(messages, matched.id, (message) => message.kind === 'tool-call' ? {
          ...message,
          callId,
          name: message.name ?? name,
          index: data.index,
          argumentsText: message.argumentsText || textValue(data.arguments),
          arguments: data.arguments,
          status: 'running',
        } : message)
      } else {
        messages = insertToolMessage(messages, {
          id,
          kind: 'tool-call',
          turnId,
          callId,
          name,
          index: data.index,
          argumentsText: textValue(data.arguments),
          arguments: data.arguments,
          status: 'running',
        }, turnId)
      }
      break
    }
    case 'tool.message': {
      const toolMessage = data.message
      const rawCallId = data.tool_call_id ?? data.call_id ?? toolMessage?.tool_call_id
      const callId = typeof rawCallId === 'string' ? rawCallId : undefined
      const name = typeof data.name === 'string' ? data.name : toolMessage?.name ?? undefined
      const existing = findToolMessage(messages, turnId, callId, data.index, name)
      const id = existing?.id ?? (callId ? toolMessageId(turnId, callId) : `tool-call:${turnId}:${event.event_id}`)
      const content = textValue(toolMessage?.content ?? data.content ?? data.output)
      const status = data.status === 'failed' ? 'failed' : 'completed'
      if (existing?.kind === 'tool-call') {
        messages = replaceMessage(messages, existing.id, (message) => message.kind === 'tool-call' ? {
          ...message,
          callId: callId ?? message.callId,
          name: message.name ?? name,
          result: content,
          status,
        } : message)
      } else {
        messages = insertToolMessage(messages, {
          id,
          kind: 'tool-call',
          turnId,
          callId: callId ?? event.event_id,
          name,
          argumentsText: '',
          result: content,
          status,
        }, turnId)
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

type DebugAction = { type: 'reset' } | { type: 'human'; content: string } | { type: 'event'; event: DebugEventEnvelope } | { type: 'error'; message: string } | { type: 'running'; value: boolean }

const reducer = (state: DebugState, action: DebugAction): DebugState => {
  if (action.type === 'reset') return initialDebugState
  if (action.type === 'human') return { ...state, messages: [...state.messages, { id: `human:${Date.now()}`, kind: 'human', content: action.content }] }
  if (action.type === 'error') return { ...state, error: action.message, isRunning: false }
  if (action.type === 'running') return { ...state, isRunning: action.value, error: action.value ? null : state.error }
  return applyDebugEvent(state, action.event)
}

export function useDebugSession(agentId: string | undefined, token: string | null, enabled = true) {
  const [state, dispatch] = useReducer(reducer, initialDebugState)
  const [input, setInput] = useState('')
  const abortRef = useRef<AbortController | null>(null)
  const identityRef = useRef<{ sessionId: string; turnId: string } | null>(null)
  const sendMessage = useCallback(async () => {
    const message = input.trim()
    if (!agentId || !token || !enabled || !message || state.isRunning) return false
    const controller = new AbortController()
    abortRef.current = controller
    dispatch({ type: 'human', content: message })
    dispatch({ type: 'running', value: true })
    setInput('')
    identityRef.current = null
    try {
      await streamAgentDebug({ agentId, token, request: state.sessionId ? { message, session_id: state.sessionId } : { message }, signal: controller.signal, onEvent: (event) => {
        const identity = identityRef.current
        if (identity && (identity.sessionId !== event.session_id || identity.turnId !== event.turn_id)) throw new DebugProtocolError()
        identityRef.current = identity ?? { sessionId: event.session_id, turnId: event.turn_id }
        flushSync(() => dispatch({ type: 'event', event }))
      } })
      dispatch({ type: 'running', value: false })
    } catch (error) {
      if (!controller.signal.aborted) dispatch({ type: 'error', message: error instanceof Error ? error.message : '调试请求失败，请稍后重试' })
      else dispatch({ type: 'running', value: false })
    } finally { if (abortRef.current === controller) abortRef.current = null }
    return true
  }, [agentId, enabled, input, state.isRunning, state.sessionId, token])
  const cancel = useCallback(() => { abortRef.current?.abort(); abortRef.current = null; dispatch({ type: 'running', value: false }) }, [])
  const clear = useCallback(() => { cancel(); dispatch({ type: 'reset' }); setInput(''); identityRef.current = null }, [cancel])
  useEffect(() => () => abortRef.current?.abort(), [])
  return { ...state, input, setInput, sendMessage, cancel, clear }
}
