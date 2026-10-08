import { useCallback, useEffect, useReducer, useRef, useState } from 'react'
import type { Reducer } from 'react'

import { flushSync } from 'react-dom'

import { streamAgentDebug } from './debug-service'
import { DebugProtocolError, initialDebugState } from './debug-types'
export { initialDebugState } from './debug-types'
import type { DebugEventEnvelope, DebugMessage, DebugState } from './debug-types'

const TERMINAL_KINDS = new Set(['run.completed', 'run.failed', 'run.cancelled'])

function textValue(value: unknown) {
  if (typeof value === 'string') return value
  if (value === null || value === undefined) return ''
  try {
    return JSON.stringify(value, null, 2)
  } catch {
    return String(value)
  }
}

function replaceMessage(messages: DebugMessage[], id: string, update: (message: DebugMessage) => DebugMessage) {
  return messages.map((message) => message.id === id ? update(message) : message)
}

export function applyDebugEvent(state: DebugState, event: DebugEventEnvelope): DebugState {
  const data = event.data ?? {}
  let messages = state.messages
  let usage = state.usage

  switch (event.kind) {
    case 'run.started':
      return { ...state, sessionId: state.sessionId ?? event.session_id, runId: event.run_id, isRunning: true, error: null }
    case 'message.started': {
      const id = String(data.message_id ?? `assistant-${event.run_id}`)
      if (!messages.some((message) => message.id === id)) {
        messages = [...messages, { id, kind: 'assistant', content: '', status: 'streaming' }]
      }
      break
    }
    case 'message.delta': {
      const id = String(data.message_id ?? `assistant-${event.run_id}`)
      const delta = data.content_delta ?? ''
      const reasoning = data.reasoning_delta ?? ''
      if (!messages.some((message) => message.id === id)) {
        messages = [...messages, { id, kind: 'assistant', content: '', status: 'streaming' }]
      }
      if (delta) {
        messages = replaceMessage(messages, id, (message) => message.kind === 'assistant'
          ? { ...message, content: message.content + delta, status: 'streaming' }
          : message)
      }
      if (reasoning) {
        const reasoningId = `${id}:reasoning`
        if (messages.some((message) => message.id === reasoningId)) {
          messages = replaceMessage(messages, reasoningId, (message) => message.kind === 'reasoning' ? { ...message, content: message.content + reasoning } : message)
        } else {
          const assistantIndex = messages.findIndex((message) => message.id === id)
          messages = [...messages.slice(0, assistantIndex), { id: reasoningId, kind: 'reasoning', content: reasoning, collapsed: true }, ...messages.slice(assistantIndex)]
        }
      }
      break
    }
    case 'message.completed': {
      const id = String(data.message_id ?? `assistant-${event.run_id}`)
      if (!messages.some((message) => message.id === id)) {
        messages = [...messages, { id, kind: 'assistant', content: textValue(data.content), finishReason: data.finish_reason, status: 'completed' }]
      } else {
        messages = replaceMessage(messages, id, (message) => message.kind === 'assistant'
          ? { ...message, content: message.content || textValue(data.content), finishReason: data.finish_reason, status: 'completed' }
          : message)
      }
      break
    }
    case 'usage':
      usage = {
        input_tokens: data.input_tokens,
        output_tokens: data.output_tokens,
        total_tokens: data.total_tokens,
        reasoning_tokens: data.reasoning_tokens,
        final: data.final,
      }
      break
    case 'tool.call.delta': {
      const callId = String(data.tool_call_id ?? data.call_id ?? `${event.run_id}:${data.index ?? 0}`)
      const id = `tool-call:${callId}`
      const delta = String(data.arguments_delta ?? '')
      const existing = messages.find((message) => message.id === id)
      if (existing?.kind === 'tool-call') {
        messages = replaceMessage(messages, id, (message) => message.kind === 'tool-call'
          ? { ...message, name: message.name ?? (typeof data.name === 'string' ? data.name : undefined), argumentsText: message.argumentsText + delta }
          : message)
      } else {
        messages = [...messages, { id, kind: 'tool-call', callId, name: typeof data.name === 'string' ? data.name : undefined, argumentsText: delta, status: 'streaming' }]
      }
      break
    }
    case 'tool.call.completed': {
      const callId = String(data.tool_call_id ?? data.call_id ?? `${event.run_id}:${data.index ?? 0}`)
      const id = `tool-call:${callId}`
      if (messages.some((message) => message.id === id)) {
        messages = replaceMessage(messages, id, (message) => message.kind === 'tool-call' ? { ...message, name: message.name ?? (typeof data.name === 'string' ? data.name : undefined), arguments: data.arguments, status: 'completed' } : message)
      } else {
        messages = [...messages, { id, kind: 'tool-call', callId, name: typeof data.name === 'string' ? data.name : undefined, argumentsText: textValue(data.arguments), arguments: data.arguments, status: 'completed' }]
      }
      break
    }
    case 'tool.message': {
      const toolMessage = data.message
      const callId = data.tool_call_id ?? data.call_id ?? toolMessage?.tool_call_id ?? undefined
      messages = [...messages, { id: `tool-result:${event.event_id}`, kind: 'tool-result', callId: typeof callId === 'string' ? callId : undefined, name: typeof data.name === 'string' ? data.name : toolMessage?.name ?? undefined, content: textValue(toolMessage?.content ?? data.content ?? data.output), status: data.status === 'failed' ? 'failed' : 'completed' }]
      break
    }
    case 'run.failed':
      messages = [...messages, { id: `status:${event.event_id}`, kind: 'status', status: 'failed', content: textValue(data.message_text ?? data.content ?? 'Agent 执行失败') }]
      break
    case 'run.cancelled':
      messages = [...messages, { id: `status:${event.event_id}`, kind: 'status', status: 'cancelled', content: '运行已取消' }]
      break
    default:
      break
  }

  return {
    ...state,
    messages,
    usage,
    sessionId: state.sessionId ?? event.session_id,
    runId: state.runId ?? event.run_id,
    isRunning: TERMINAL_KINDS.has(event.kind) ? false : state.isRunning,
    error: event.kind === 'run.failed' ? textValue(data.message_text ?? data.content ?? 'Agent 执行失败') : state.error,
  }
}

type DebugAction =
  | { type: 'reset' }
  | { type: 'human'; content: string }
  | { type: 'event'; event: DebugEventEnvelope }
  | { type: 'error'; message: string }
  | { type: 'running'; value: boolean }

const reducer: Reducer<DebugState, DebugAction> = (state, action) => {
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
  const identityRef = useRef<{ sessionId: string; runId: string } | null>(null)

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
      await streamAgentDebug({
        agentId,
        token,
        request: state.sessionId ? { message, session_id: state.sessionId } : { message },
        signal: controller.signal,
        onEvent: (event) => {
          const identity = identityRef.current
          if (identity && (identity.sessionId !== event.session_id || identity.runId !== event.run_id)) {
            throw new DebugProtocolError()
          }
          identityRef.current = identity ?? { sessionId: event.session_id, runId: event.run_id }
          flushSync(() => dispatch({ type: 'event', event }))
        },
      })
      dispatch({ type: 'running', value: false })
    } catch (error) {
      if (!controller.signal.aborted) dispatch({ type: 'error', message: error instanceof Error ? error.message : '调试请求失败，请稍后重试' })
      else dispatch({ type: 'running', value: false })
    } finally {
      if (abortRef.current === controller) abortRef.current = null
    }
    return true
  }, [agentId, enabled, input, state.isRunning, state.sessionId, token])

  const cancel = useCallback(() => {
    abortRef.current?.abort()
    abortRef.current = null
    dispatch({ type: 'running', value: false })
  }, [])

  const clear = useCallback(() => {
    cancel()
    dispatch({ type: 'reset' })
    setInput('')
    identityRef.current = null
  }, [cancel])

  useEffect(() => () => abortRef.current?.abort(), [])

  return { ...state, input, setInput, sendMessage, cancel, clear }
}
