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

  it('merges a tool result into the existing tool message', () => {
    let state = applyDebugEvent(initialDebugState, { ...base, kind: 'message.started', data: { message_id: 'message-1' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:2', event_seq: 2, kind: 'tool.call.delta', data: { tool_call_id: 'call-1', name: 'lookup', arguments_delta: '{"city":"Shanghai"}' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:3', event_seq: 3, kind: 'tool.message', data: { tool_call_id: 'call-1', name: 'lookup', content: '{"temperature":20}' } })
    expect(state.messages.filter((message) => message.kind === 'tool-call')).toHaveLength(1)
    expect(state.messages).toContainEqual(expect.objectContaining({ kind: 'tool-call', callId: 'call-1', result: '{"temperature":20}', status: 'completed' }))
    expect(state.messages.some((message) => message.kind === 'tool-result')).toBe(false)
  })

  it('keeps reasoning and tool messages separate', () => {
    let state = applyDebugEvent(initialDebugState, { ...base, kind: 'message.delta', data: { message_id: 'message-1', reasoning_delta: 'think' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:2', event_seq: 2, kind: 'tool.call.delta', data: { tool_call_id: 'call-1', name: 'lookup', arguments_delta: '{' } })
    expect(state.messages).toEqual(expect.arrayContaining([
      expect.objectContaining({ kind: 'reasoning', content: 'think' }),
      expect.objectContaining({ kind: 'tool-call', callId: 'call-1', argumentsText: '{' }),
    ]))
  })

  it('does not create visible assistant placeholders for tool-only model runs', () => {
    let state = applyDebugEvent(initialDebugState, { ...base, kind: 'message.started', data: { message_id: 'model-run-1' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:2', event_seq: 2, kind: 'tool.call.delta', data: { message_id: 'model-run-1', tool_call_id: 'call-time', name: 'get_current_time', arguments_delta: '{}' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:3', event_seq: 3, kind: 'tool.message', data: { tool_call_id: 'call-time', name: 'get_current_time', content: 'now' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:4', event_seq: 4, kind: 'message.completed', data: { message_id: 'model-run-1', content: '', finish_reason: 'stop' } })

    expect(state.messages).toEqual([expect.objectContaining({ kind: 'tool-call', callId: 'call-time', status: 'completed' })])
  })
  it('updates the existing loading row when tool execution starts', () => {
    let state = applyDebugEvent(initialDebugState, { ...base, kind: 'tool.call.delta', data: { tool_call_id: 'call-time', name: 'get_current_time', arguments_delta: '{}' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:2', event_seq: 2, kind: 'tool.call.started', data: { tool_call_id: 'call-time', name: 'get_current_time', input: {} } })

    expect(state.messages).toHaveLength(1)
    expect(state.messages[0]).toMatchObject({ kind: 'tool-call', callId: 'call-time', name: 'get_current_time', status: 'running' })
  })

  it('keeps one card when only the result carries a call id', () => {
    let state = applyDebugEvent(initialDebugState, { ...base, kind: 'message.started', data: { message_id: 'model-run-1' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:2', event_seq: 2, kind: 'tool.call.delta', data: { message_id: 'model-run-1', name: 'get_current_time', arguments_delta: '{}', index: 0 } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:3', event_seq: 3, kind: 'tool.call.started', data: { name: 'get_current_time', input: {} } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:4', event_seq: 4, kind: 'tool.message', data: { tool_call_id: 'call_actual', name: 'get_current_time', content: '20:15' } })

    expect(state.messages).toHaveLength(1)
    expect(state.messages[0]).toMatchObject({
      kind: 'tool-call',
      name: 'get_current_time',
      argumentsText: '{}',
      result: '20:15',
      status: 'completed',
    })
  })

  it('does not guess when several tool calls are open and events lack ids', () => {
    let state = applyDebugEvent(initialDebugState, { ...base, kind: 'message.started', data: { message_id: 'model-run-1' } })
    state = applyDebugEvent(state, { ...base, kind: 'message.delta', data: { message_id: 'model-run-1', tool_call_deltas: [{ name: 'search', arguments_delta: '{}', index: 0 }] } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:2', event_seq: 2, kind: 'message.delta', data: { message_id: 'model-run-1', tool_call_deltas: [{ name: 'search', arguments_delta: '{}', index: 1 }] } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:3', event_seq: 3, kind: 'tool.message', data: { name: 'search', content: 'first' } })

    expect(state.messages).toHaveLength(2)
    expect(state.messages.every((message) => message.kind === 'tool-call' && message.status === 'streaming')).toBe(true)
  })

  it('ignores finish-only empty model runs after tool execution', () => {
    let state = applyDebugEvent(initialDebugState, { ...base, kind: 'message.started', data: { message_id: 'model-run-1' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:2', event_seq: 2, kind: 'message.completed', data: { message_id: 'model-run-1', content: '', finish_reason: 'stop' } })

    expect(state.messages).toEqual([])
  })


  it('keeps assistant and tool segments in stream order', () => {
    let state = applyDebugEvent(initialDebugState, { ...base, kind: 'message.started', data: { message_id: 'message-a' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:2', event_seq: 2, kind: 'message.delta', data: { message_id: 'message-a', content_delta: '先看目录' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:3', event_seq: 3, kind: 'tool.call.started', data: { tool_call_id: 'call-ls', name: 'ls', index: 0, message_id: 'message-a', input: '{}' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:4', event_seq: 4, kind: 'message.started', data: { message_id: 'message-b' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:5', event_seq: 5, kind: 'message.delta', data: { message_id: 'message-b', content_delta: '现在写文件' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:3', event_seq: 3, kind: 'tool.call.started', data: { tool_call_id: 'call-write', name: 'write_file', index: 0, message_id: 'message-b', input: '{}' } })
    expect(state.messages.map((message) => message.kind === 'assistant' ? message.content : message.kind)).toEqual(['先看目录', 'tool-call', '现在写文件', 'tool-call'])
  })

  it('completes only the matching tool row', () => {
    let state = applyDebugEvent(initialDebugState, { ...base, kind: 'tool.call.started', data: { tool_call_id: 'call-ls', name: 'ls', index: 0, message_id: 'message-a', input: '{}' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:2', event_seq: 2, kind: 'tool.call.started', data: { tool_call_id: 'call-write', name: 'write_file', index: 0, message_id: 'message-b', input: '{}' } })
    state = applyDebugEvent(state, { ...base, event_id: 'turn-1:3', event_seq: 3, kind: 'tool.message', data: { tool_call_id: 'call-ls', name: 'ls', content: 'done' } })
    expect(state.messages).toEqual([
      expect.objectContaining({ callId: 'call-ls', status: 'completed' }),
      expect.objectContaining({ callId: 'call-write', status: 'running' }),
    ])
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
