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

  it('merges a tool result into the existing tool message', () => {
    let state = applyDebugEvent(initialDebugState, { ...base, kind: 'message.started', data: { message_id: 'message-1' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:2', event_seq: 2, kind: 'tool.call.delta', data: { tool_call_id: 'call-1', name: 'lookup', arguments_delta: '{"city":"Shanghai"}' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:3', event_seq: 3, kind: 'tool.message', data: { tool_call_id: 'call-1', name: 'lookup', content: '{"temperature":20}' } })
    expect(state.messages.filter((message) => message.kind === 'tool-call')).toHaveLength(1)
    expect(state.messages).toContainEqual(expect.objectContaining({ kind: 'tool-call', callId: 'call-1', result: '{"temperature":20}', status: 'completed' }))
    expect(state.messages.some((message) => message.kind === 'tool-result')).toBe(false)
  })

  it('keeps tool messages before the final assistant message', () => {
    let state = applyDebugEvent(initialDebugState, { ...base, kind: 'message.started', data: { message_id: 'message-1' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:2', event_seq: 2, kind: 'tool.call.delta', data: { tool_call_id: 'call-1', name: 'first', arguments_delta: '{}' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:3', event_seq: 3, kind: 'tool.call.delta', data: { tool_call_id: 'call-2', name: 'second', arguments_delta: '{}' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:4', event_seq: 4, kind: 'message.completed', data: { message_id: 'message-1', content: 'answer' } })
    expect(state.messages.map((message) => message.kind)).toEqual(['tool-call', 'tool-call', 'assistant'])
  })

  it('creates one fallback tool row when the result arrives first', () => {
    const state = applyDebugEvent(initialDebugState, { ...base, kind: 'tool.message', data: { tool_call_id: 'call-1', name: 'lookup', content: 'result' } })
    expect(state.messages).toEqual([expect.objectContaining({ kind: 'tool-call', callId: 'call-1', result: 'result', status: 'completed' })])
  })

  it('keeps later-turn tool messages after earlier-turn assistant messages', () => {
    let state = applyDebugEvent(initialDebugState, { ...base, kind: 'message.completed', data: { message_id: 'message-1', content: 'answer-1' } })
    state = applyDebugEvent(state, { ...base, turn_id: 'turn-2', event_id: 'turn-2:1', event_seq: 1, kind: 'tool.call.delta', data: { tool_call_id: 'call-1', name: 'lookup', arguments_delta: '{}' } })
    state = applyDebugEvent(state, { ...base, turn_id: 'turn-2', event_id: 'turn-2:2', event_seq: 2, kind: 'message.completed', data: { message_id: 'message-2', content: 'answer-2' } })

    expect(state.messages.map((message) => message.id)).toEqual(['message-1', 'tool-call:turn-2:call-1', 'message-2'])
    expect(state.messages[1]).toMatchObject({ turnId: 'turn-2', kind: 'tool-call', name: 'lookup' })
  })

  it('does not merge same-call identifiers across turns', () => {
    let state = applyDebugEvent(initialDebugState, { ...base, kind: 'tool.call.delta', data: { tool_call_id: 'call-1', name: 'lookup', arguments_delta: '{"first":true}' } })
    state = applyDebugEvent(state, { ...base, turn_id: 'turn-2', event_id: 'turn-2:1', event_seq: 1, kind: 'tool.call.delta', data: { tool_call_id: 'call-1', name: 'lookup', arguments_delta: '{"second":true}' } })

    expect(state.messages.filter((message) => message.kind === 'tool-call')).toHaveLength(2)
    expect(state.messages.map((message) => message.kind === 'human' ? undefined : message.turnId)).toEqual(['turn-1', 'turn-2'])
  })
  it('marks terminal events as no longer running', () => {
    const state = applyDebugEvent({ ...initialDebugState, isRunning: true }, { ...base, kind: 'turn.completed', data: {} })
    expect(state.isRunning).toBe(false)
  })
})
