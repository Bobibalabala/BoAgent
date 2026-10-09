import { describe, expect, it } from 'vitest'

import { applyDebugEvent, initialDebugState } from './useDebugSession'

const base = { event_id: 'turn-1:1', turn_id: 'turn-1', session_id: 'server-session', event_seq: 1, timestamp: 'now' }

describe('debug event aggregation', () => {
  it('stores server session and aggregates assistant deltas', () => {
    let state = applyDebugEvent(initialDebugState, { ...base, kind: 'message.started', data: { message_id: 'message-1' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:2', event_seq: 2, kind: 'message.delta', data: { message_id: 'message-1', content_delta: 'hello' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:3', event_seq: 3, kind: 'message.delta', data: { message_id: 'message-1', content_delta: ' world' } })
    expect(state.sessionId).toBe('server-session')
    expect(state.messages).toContainEqual(expect.objectContaining({ id: 'message-1', content: 'hello world' }))
  })

  it('places reasoning before its assistant message and aggregates deltas', () => {
    let state = applyDebugEvent(initialDebugState, { ...base, kind: 'message.delta', data: { message_id: 'message-1', reasoning_delta: 'think-1' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:2', event_seq: 2, kind: 'message.delta', data: { message_id: 'message-1', content_delta: 'answer-1', reasoning_delta: ' think-2' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:3', event_seq: 3, kind: 'message.delta', data: { message_id: 'message-1', content_delta: ' answer-2', reasoning_delta: ' think-3' } })
    expect(state.messages.map((message) => message.kind)).toEqual(['reasoning', 'assistant'])
    expect(state.messages[0]).toMatchObject({ kind: 'reasoning', content: 'think-1 think-2 think-3', collapsed: true })
    expect(state.messages[1]).toMatchObject({ kind: 'assistant', content: 'answer-1 answer-2' })
  })

  it('inserts reasoning before an already-started assistant message', () => {
    let state = applyDebugEvent(initialDebugState, { ...base, kind: 'message.started', data: { message_id: 'message-1' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:2', event_seq: 2, kind: 'message.delta', data: { message_id: 'message-1', reasoning_delta: 'think' } })
    expect(state.messages.map((message) => message.kind)).toEqual(['reasoning', 'assistant'])
  })

  it('keeps reasoning and tool messages separate', () => {
    let state = applyDebugEvent(initialDebugState, { ...base, kind: 'message.delta', data: { message_id: 'message-1', reasoning_delta: 'think' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:2', event_seq: 2, kind: 'tool.call.delta', data: { tool_call_id: 'call-1', name: 'lookup', arguments_delta: '{' } })
    expect(state.messages).toEqual(expect.arrayContaining([
      expect.objectContaining({ kind: 'reasoning', content: 'think' }),
      expect.objectContaining({ kind: 'tool-call', callId: 'call-1', argumentsText: '{' }),
    ]))
  })

  it('marks terminal events as no longer running', () => {
    const state = applyDebugEvent({ ...initialDebugState, isRunning: true }, { ...base, kind: 'turn.completed', data: {} })
    expect(state.isRunning).toBe(false)
  })
})
