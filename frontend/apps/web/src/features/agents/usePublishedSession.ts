import { useCallback, useEffect, useReducer, useRef, useState } from 'react'
import { flushSync } from 'react-dom'

import { streamAgentPublished } from './stream-service'
import { attachmentService } from './attachment-service'
import type { AttachmentMetadata } from './attachment-service'
import { applyDebugEvent } from './useDebugSession'
import type { DebugEventEnvelope, DebugState } from './debug-types'
import { initialDebugState } from './debug-types'

interface PendingAttachment {
  localId: string
  file: File
  metadata?: AttachmentMetadata
  error?: string
  isUploading: boolean
}

interface PublishedState extends Omit<DebugState, 'messages'> {
  messages: Array<DebugState['messages'][number] & { attachments?: AttachmentMetadata[] }>
}

interface PublishedAction {
  type: 'reset' | 'human' | 'event' | 'error' | 'running' | 'session'
  content?: string
  event?: DebugEventEnvelope
  message?: string
  value?: boolean
  sessionId?: string
  attachments?: AttachmentMetadata[]
}

function reducer(state: PublishedState, action: PublishedAction): PublishedState {
  if (action.type === 'reset') return initialDebugState
  if (action.type === 'session') return { ...state, sessionId: action.sessionId ?? null }
  if (action.type === 'human') return { ...state, messages: [...state.messages, { id: `human:${Date.now()}`, kind: 'human', content: action.content ?? '', attachments: action.attachments }] }
  if (action.type === 'error') return { ...state, error: action.message ?? '正式对话请求失败，请稍后重试', isRunning: false }
  if (action.type === 'running') return { ...state, isRunning: action.value ?? false, error: action.value ? null : state.error }
  return action.event ? applyDebugEvent(state, action.event) : state
}

export function usePublishedSession(agentId: string | undefined, token: string | null) {
  const [state, dispatch] = useReducer(reducer, initialDebugState)
  const [input, setInput] = useState('')
  const [attachments, setAttachments] = useState<PendingAttachment[]>([])
  const abortRef = useRef<AbortController | null>(null)
  const identityRef = useRef<{ sessionId: string; turnId: string } | null>(null)

  const addAttachments = useCallback(async (files: File[]) => {
    if (!agentId || !token || state.isRunning) return
    const available = Math.max(0, 5 - attachments.length)
    const selected = files.slice(0, available)
    if (!selected.length) return
    const uploadIds = selected.map((file) => `${Date.now()}:${Math.random()}:${file.name}`)
    setAttachments((current) => [
      ...current,
      ...selected.map((file, index) => ({ localId: uploadIds[index], file, isUploading: true })),
    ])
    let currentSessionId = state.sessionId
    for (let index = 0; index < selected.length; index += 1) {
      const localId = uploadIds[index]
      try {
        const result = await attachmentService.upload(
          agentId,
          selected[index],
          token,
          currentSessionId ?? undefined,
        )
        setAttachments((current) => current.map((item) => item.localId === localId
          ? { ...item, metadata: result, isUploading: false }
          : item))
        currentSessionId = result.session_id
        if (!state.sessionId) dispatch({ type: 'session', sessionId: result.session_id })
      } catch (error) {
        setAttachments((current) => current.map((item) => item.localId === localId
          ? { ...item, error: error instanceof Error ? error.message : '附件上传失败', isUploading: false }
          : item))
      }
    }
  }, [agentId, attachments.length, state.isRunning, state.sessionId, token])

  const removeAttachment = useCallback((localId: string) => {
    setAttachments((current) => current.filter((item) => item.localId !== localId))
  }, [])

  const sendMessage = useCallback(async () => {
    const message = input.trim()
    const attachmentsReady = attachments.every((item) => item.metadata && !item.error && !item.isUploading)
    const attachmentIds = attachments.flatMap((item) => item.metadata ? [item.metadata.file_id] : [])
    if (!agentId || !token || (!message && !attachmentIds.length) || !attachmentsReady || state.isRunning) return false
    const controller = new AbortController()
    abortRef.current = controller
    dispatch({ type: 'human', content: message, attachments: attachments.flatMap((item) => item.metadata ? [item.metadata] : []) })
    dispatch({ type: 'running', value: true })
    setInput('')
    identityRef.current = null
    try {
      await streamAgentPublished({
        agentId,
        token,
        request: {
          blocks: [
            ...(message ? [{ type: 'text' as const, text: message }] : []),
            ...attachments.flatMap((item) => item.metadata ? [{
              type: item.metadata.mime_type.startsWith('image/') ? 'image' as const : 'file' as const,
              file_id: item.metadata.file_id,
            }] : []),
          ],
          version: 'published',
          ...(state.sessionId ? { session_id: state.sessionId } : {}),
        },
        signal: controller.signal,
        onEvent: (event) => {
          const identity = identityRef.current
          if (identity && (identity.sessionId !== event.session_id || identity.turnId !== event.turn_id)) throw new Error('正式对话流标识不一致')
          identityRef.current = identity ?? { sessionId: event.session_id, turnId: event.turn_id }
          flushSync(() => dispatch({ type: 'event', event }))
        },
      })
      dispatch({ type: 'running', value: false })
      setAttachments([])
    } catch (error) {
      if (!controller.signal.aborted) dispatch({ type: 'error', message: error instanceof Error ? error.message : '正式对话请求失败，请稍后重试' })
      else dispatch({ type: 'running', value: false })
    } finally { if (abortRef.current === controller) abortRef.current = null }
    return true
  }, [agentId, attachments, input, state.isRunning, state.sessionId, token])

  const cancel = useCallback(() => { abortRef.current?.abort(); abortRef.current = null; dispatch({ type: 'running', value: false }) }, [])
  const clear = useCallback(() => { cancel(); dispatch({ type: 'reset' }); setInput(''); setAttachments([]); identityRef.current = null }, [cancel])
  useEffect(() => () => abortRef.current?.abort(), [])
  return { ...state, input, setInput, attachments, addAttachments, removeAttachment, sendMessage, cancel, clear }
}
