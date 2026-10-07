import type { DebugEventEnvelope } from './debug-types'

const EVENT_SEPARATOR = /\r?\n\r?\n/

function nextPaint() {
  return new Promise<void>((resolve) => setTimeout(resolve, 0))
}

export function parseSseEventBlock(block: string): DebugEventEnvelope | null {
  const data = block
    .split(/\r?\n/)
    .filter((line) => line.startsWith('data:'))
    .map((line) => line.slice(5).trimStart())
    .join('\n')

  if (!data) return null
  try {
    return JSON.parse(data) as DebugEventEnvelope
  } catch {
    throw new Error('调试流数据格式错误')
  }
}

export function createSseParser(onEvent: (event: DebugEventEnvelope) => void | Promise<void>) {
  let buffer = ''

  async function push(chunk: string) {
    buffer += chunk
    const parts = buffer.split(EVENT_SEPARATOR)
    buffer = parts.pop() ?? ''
    for (const part of parts) {
      const event = parseSseEventBlock(part)
      if (event) {
        await onEvent(event)
        await nextPaint()
      }
    }
  }

  async function flush() {
    const event = parseSseEventBlock(buffer)
    buffer = ''
    if (event) {
      await onEvent(event)
      await nextPaint()
    }
  }

  return { push, flush }
}

export function splitSseChunk(buffer: string, chunk: string) {
  const parts = `${buffer}${chunk}`.split(EVENT_SEPARATOR)
  return {
    events: parts.slice(0, -1).map(parseSseEventBlock).filter((event): event is DebugEventEnvelope => event !== null),
    buffer: parts[parts.length - 1] ?? '',
  }
}
