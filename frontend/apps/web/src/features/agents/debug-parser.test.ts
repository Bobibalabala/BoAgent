import { describe, expect, it } from 'vitest'

import { createSseParser, parseSseEventBlock } from './debug-parser'

const event = { schema_version: 1, event_id: 'run-1:1', run_id: 'run-1', session_id: 'session-1', seq: 1, kind: 'run.started', data: {}, timestamp: 'now' }

describe('debug SSE parser', () => {
  it('parses data lines and supports split chunks', () => {
    const received: typeof event[] = []
    const parser = createSseParser((value) => { received.push(value as typeof event) })
    const payload = `event: turn.chunk\nid: run-1:1\ndata: ${JSON.stringify(event)}\n\n`

    parser.push(payload.slice(0, 28))
    parser.push(payload.slice(28))

    expect(received).toEqual([event])
  })

  it('flushes a final event without a blank line', () => {
    const received: typeof event[] = []
    const parser = createSseParser((value) => { received.push(value as typeof event) })
    parser.push(`data: ${JSON.stringify(event)}`)
    parser.flush()
    expect(received[0]).toEqual(event)
  })

  it('hides malformed event details behind a stable error', () => {
    expect(() => parseSseEventBlock('data: {not-json}')).toThrow('调试流数据格式错误')
  })
})
