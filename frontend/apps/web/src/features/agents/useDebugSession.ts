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

function insertMessageAtEnd(messages: DebugMessage[], message: DebugMessage) {
  return [...messages, message]
}
function toolMessageId(turnId: string, callId: string) {
  return `tool-call:${turnId}:${callId}`
}

function sameTurn(message: DebugMessage, turnId: string) {
  return message.kind !== 'human' && message.turnId === turnId
}

function isOpenTool(message: DebugMessage) {
  return message.kind === 'tool-call' && (message.status === 'streaming' || message.status === 'running')
}

interface ToolCardLookup {
  callId?: string
  messageId?: string
  index?: number
  name?: string
}

/**
 * 找到一次工具调用对应的唯一卡片。
 *
 * 真实流里 `tool_call_id` 并不可靠：LangChain 的 `on_tool_start` 不带 ID，
 * 模型流的后续分块也只带参数片段、没有 ID 和工具名。因此按
 * `call_id → 同一模型消息内的调用序号 → 唯一未完成调用` 依次收敛，
 * 保证一次调用只有一张卡片。只要同名或未完成的候选多于一个就返回
 * `undefined`，绝不猜测关联。
 */
function findToolCard(messages: DebugMessage[], turnId: string, { callId, messageId, index, name }: ToolCardLookup) {
  const turnMessages = messages.filter((message) => sameTurn(message, turnId))
  if (callId) {
    const exact = turnMessages.find((message) => message.kind === 'tool-call' && message.callId === callId)
    if (exact) return exact
  }
  // 调用序号只在所属模型消息内唯一：一次工具执行前后的两次模型调用都从 0 开始。
  if (index !== undefined) {
    const indexed = turnMessages.find((message) => message.kind === 'tool-call' && message.index === index && message.messageId === messageId)
    if (indexed) return indexed
    // index 是模型调用批次内的唯一位置；找不到时不能并入另一个调用。
    return undefined
  }
  const open = turnMessages.filter(isOpenTool)
  if (name) {
    const named = open.filter((message) => message.kind === 'tool-call' && message.name === name)
    if (named.length === 1) return named[0]
    if (named.length > 1) return undefined
    const unnamed = open.filter((message) => message.kind === 'tool-call' && !message.name)
    return unnamed.length === 1 ? unnamed[0] : undefined
  }
  return open.length === 1 ? open[0] : undefined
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
      break
    case 'message.delta': {
      const delta = data.content_delta ?? ''
      const reasoning = data.reasoning_delta ?? ''
      const toolCallDeltas = data.tool_call_deltas ?? []
      if (toolCallDeltas.length > 0 && !reasoning && !delta) {
        for (const toolDelta of toolCallDeltas) {
          const name = toolDelta.name
          const argumentsText = textValue(toolDelta.arguments_delta ?? toolDelta.args)
          const callId = toolDelta.call_id ?? toolDelta.id ?? (toolDelta.index !== undefined ? `${assistantId}:${toolDelta.index}` : undefined)
          if (!callId) continue
          const existing = findToolCard(messages, turnId, { callId, messageId: assistantId, index: toolDelta.index, name })
          if (existing?.kind === 'tool-call') {
          messages = replaceMessage(messages, existing.id, (message) => message.kind === 'tool-call' ? {
            ...message,
            messageId: message.messageId ?? assistantId,
            name: message.name ?? name,
            argumentsText: message.argumentsText + argumentsText,
            status: 'streaming',
            } : message)
          } else {
            messages = insertMessageAtEnd(messages, {
              id: toolMessageId(turnId, callId),
              kind: 'tool-call',
              turnId,
              messageId: assistantId,
              callId,
              index: toolDelta.index,
              name,
              argumentsText,
              status: 'streaming',
            })
          }
        }
        break
      }
      if (!messages.some((message) => message.id === assistantId)) messages = [...messages, { id: assistantId, kind: 'assistant', messageId: assistantId, turnId, content: '', status: 'streaming' }]
      if (delta) messages = replaceMessage(messages, assistantId, (message) => message.kind === 'assistant' ? { ...message, content: message.content + delta, status: 'streaming' } : message)
      if (reasoning) {
        const reasoningId = `${assistantId}:reasoning`
        if (messages.some((message) => message.id === reasoningId)) messages = replaceMessage(messages, reasoningId, (message) => message.kind === 'reasoning' ? { ...message, content: message.content + reasoning } : message)
        else { const index = messages.findIndex((message) => message.id === assistantId); messages = [...messages.slice(0, index), { id: reasoningId, kind: 'reasoning', turnId, content: reasoning, collapsed: true }, ...messages.slice(index)] }
      }
      break
    }
    case 'message.completed': {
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
      const name = typeof data.name === 'string' ? data.name : undefined
      const messageId = typeof data.message_id === 'string' ? data.message_id : undefined
      const existing = findToolCard(messages, turnId, { callId, messageId, index: data.index, name })
      if (existing?.kind === 'tool-call') {
        // 保留卡片原本的 callId：后续结果事件按同一个 key 命中，不会新建第二张卡片。
        messages = replaceMessage(messages, existing.id, (message) => message.kind === 'tool-call' ? {
          ...message,
          name: message.name ?? name,
          messageId: message.messageId ?? messageId,
          argumentsText: message.argumentsText || textValue(data.input),
          status: 'running',
        } : message)
      } else if (callId || name) {
        // 没有参数增量时（部分 provider 只在完整消息里给出调用），这张卡片就是
        // 唯一的呈现入口，必须先把加载态显示出来。
        const cardId = callId ?? `${turnId}:${messageId ?? 'tool'}:${name}`
        messages = insertMessageAtEnd(messages, {
          id: toolMessageId(turnId, cardId),
          kind: 'tool-call',
          turnId,
          messageId,
          callId: cardId,
          name,
          argumentsText: textValue(data.input),
          status: 'running',
        })
      }
      break
    }
    case 'tool.call.delta': {
      const rawCallId = data.tool_call_id ?? data.call_id
      const callId = typeof rawCallId === 'string' && rawCallId ? rawCallId : undefined
      if (!callId && data.index === undefined) break
      const delta = String(data.arguments_delta ?? '')
      const name = typeof data.name === 'string' ? data.name : undefined
      const matched = findToolCard(messages, turnId, { callId, messageId: assistantId, index: data.index, name })
      const resolvedCallId = matched?.kind === 'tool-call' ? matched.callId : callId ?? `${assistantId}:${data.index ?? 0}`
      const id = matched?.id ?? toolMessageId(turnId, resolvedCallId)
      if (matched?.kind === 'tool-call') {
        messages = replaceMessage(messages, matched.id, (message) => message.kind === 'tool-call' ? {
          ...message,
          messageId: message.messageId ?? assistantId,
          name: message.name ?? name,
          index: message.index ?? data.index,
          argumentsText: message.argumentsText + delta,
          status: 'streaming',
        } : message)
      } else {
        messages = insertMessageAtEnd(messages, {
          id,
          kind: 'tool-call',
          turnId,
          callId: resolvedCallId,
          name,
          index: data.index,
          argumentsText: delta,
          status: 'streaming',
        })
      }
      break
    }
    case 'tool.call.completed': {
      const rawCallId = data.tool_call_id ?? data.call_id
      const callId = typeof rawCallId === 'string' && rawCallId ? rawCallId : undefined
      if (!callId && data.index === undefined) break
      const name = typeof data.name === 'string' ? data.name : undefined
      const matched = findToolCard(messages, turnId, { callId, messageId: assistantId, index: data.index, name })
      const resolvedCallId = matched?.kind === 'tool-call' ? matched.callId : callId ?? `${assistantId}:${data.index ?? 0}`
      const id = matched?.id ?? toolMessageId(turnId, resolvedCallId)
      if (matched?.kind === 'tool-call') {
        messages = replaceMessage(messages, matched.id, (message) => message.kind === 'tool-call' ? {
          ...message,
          name: message.name ?? name,
          index: message.index ?? data.index,
          argumentsText: message.argumentsText || textValue(data.arguments),
          arguments: data.arguments,
          status: 'running',
        } : message)
      } else {
        messages = insertMessageAtEnd(messages, {
          id,
          kind: 'tool-call',
          turnId,
          callId: resolvedCallId,
          name,
          index: data.index,
          argumentsText: textValue(data.arguments),
          arguments: data.arguments,
          status: 'running',
        })
      }
      break
    }
    case 'tool.message': {
      const toolMessage = data.message
      const rawCallId = data.tool_call_id ?? data.call_id ?? toolMessage?.tool_call_id
      const callId = typeof rawCallId === 'string' && rawCallId ? rawCallId : undefined
      const name = typeof data.name === 'string' ? data.name : toolMessage?.name ?? undefined
      const adopted = findToolCard(messages, turnId, { callId, index: data.index, name })
      const content = textValue(toolMessage?.content ?? data.content ?? data.output)
      const status = data.status === 'failed' ? 'failed' : 'completed'
      if (adopted?.kind === 'tool-call') {
        messages = replaceMessage(messages, adopted.id, (message) => message.kind === 'tool-call' ? {
          ...message,
          name: message.name ?? name,
          result: content,
          status,
        } : message)
      } else if (callId) {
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
