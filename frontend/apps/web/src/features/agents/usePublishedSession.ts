import { useCallback, useEffect, useReducer, useRef, useState } from 'react'
import { flushSync } from 'react-dom'

import { streamAgentPublished } from './stream-service'
import { applyDebugEvent } from './useDebugSession'
import type { DebugEventEnvelope, DebugState } from './debug-types'
import { initialDebugState } from './debug-types'

interface PublishedAction {
  type: 'reset' | 'human' | 'event' | 'error' | 'running'
  content?: string
  event?: DebugEventEnvelope
  message?: string
  value?: boolean
}

function reducer(state: DebugState, action: PublishedAction): DebugState {
  if (action.type === 'reset') return initialDebugState
  if (action.type === 'human') {
    return { ...state, messages: [...state.messages, { id: `human:${Date.now()}`, kind: 'human', content: action.content ?? '' }] }
  }
  if (action.type === 'error') return { ...state, error: action.message ?? '正式对话请求失败，请稍后重试', isRunning: false }
  if (action.type === 'running') return { ...state, isRunning: action.value ?? false, error: action.value ? null : state.error }
  return action.event ? applyDebugEvent(state, action.event) : state
}

export function usePublishedSession(agentId: string | undefined, token: string | null) {
  const [state, dispatch] = useReducer(reducer, initialDebugState)
  const [input, setInput] = useState('')
  const abortRef = useRef<AbortController | null>(null)
  const identityRef = useRef<{ sessionId: string; runId: string } | null>(null)

  const sendMessage = useCallback(async () => {
    const message = input.trim()
    if (!agentId || !token || !message || state.isRunning) return false
    const controller = new AbortController()
    abortRef.current = controller
    dispatch({ type: 'human', content: message })
    dispatch({ type: 'running', value: true })
    setInput('')
    identityRef.current = null

    try {
      await streamAgentPublished({
        agentId,
        token,
        request: {
          message,
          version: 'published',
          ...(state.sessionId ? { session_id: state.sessionId } : {}),
        },
        signal: controller.signal,
        onEvent: (event) => {
          const identity = identityRef.current
          if (identity && (identity.sessionId !== event.session_id || identity.runId !== event.run_id)) {
            throw new Error('正式对话流标识不一致')
          }
          identityRef.current = identity ?? { sessionId: event.session_id, runId: event.run_id }
          flushSync(() => dispatch({ type: 'event', event }))
        },
      })
      dispatch({ type: 'running', value: false })
    } catch (error) {
      if (!controller.signal.aborted) {
        dispatch({ type: 'error', message: error instanceof Error ? error.message : '正式对话请求失败，请稍后重试' })
      } else {
        dispatch({ type: 'running', value: false })
      }
    } finally {
      if (abortRef.current === controller) abortRef.current = null
    }
    return true
  }, [agentId, input, state.isRunning, state.sessionId, token])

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
