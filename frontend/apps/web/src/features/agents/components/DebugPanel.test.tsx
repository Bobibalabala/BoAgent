import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import type { DebugMessage, DebugUsage } from '../debug-types'
import { DebugPanel } from './DebugPanel'

const { session } = vi.hoisted(() => ({
  session: {
    messages: [] as DebugMessage[],
    sessionId: null as string | null,
    usage: null as DebugUsage | null,
    isRunning: false,
    error: null as string | null,
    input: '',
    setInput: vi.fn(),
    sendMessage: vi.fn(),
    cancel: vi.fn(),
  },
}))

vi.mock('../useDebugSession', () => ({
  useDebugSession: () => session,
}))

function resetSession() {
  Object.assign(session, {
    messages: [],
    sessionId: null,
    usage: null,
    isRunning: false,
    error: null,
    input: '',
    setInput: vi.fn(),
    sendMessage: vi.fn(),
    cancel: vi.fn(),
  })
}

describe('DebugPanel', () => {
  beforeEach(resetSession)

  it('keeps the message viewport scrollable and the composer separate', () => {
    const { container } = render(<DebugPanel agentId="agent-1" token="token" />)
    const viewport = screen.getByRole('log')
    const composer = screen.getByRole('textbox', { name: '调试消息' })
    expect(viewport.className).toContain('overflow-y-auto')
    expect(viewport.className).toContain('overflow-x-hidden')
    expect(viewport.className).toContain('min-h-0')
    expect(composer.closest('form')?.className).toContain('shrink-0')
    expect(container.querySelector('section')?.className).toContain('min-w-0')
  })
  it('shows a dynamic waiting state before the first content delta', () => {
    session.isRunning = true
    session.messages = [{ id: 'human:1', kind: 'human', content: 'hello' }]
    render(<DebugPanel agentId="agent-1" token="token" />)
    expect(screen.getByRole('status', { name: '正在等待 Agent 响应' })).toBeInTheDocument()
    expect(screen.getByLabelText('正在等待 Agent 响应').querySelector('svg')).toHaveClass('animate-spin')
  })

  it('hides the waiting state after reasoning or answer content arrives', () => {
    session.isRunning = true
    session.messages = [{ id: 'message-1:reasoning', kind: 'reasoning', content: 'think', collapsed: true }]
    const { rerender } = render(<DebugPanel agentId="agent-1" token="token" />)
    expect(screen.queryByRole('status', { name: '正在等待 Agent 响应' })).not.toBeInTheDocument()
    session.messages = [{ id: 'message-1', kind: 'assistant', content: 'answer', status: 'streaming' }]
    rerender(<DebugPanel agentId="agent-1" token="token" />)
    expect(screen.queryByRole('status', { name: '正在等待 Agent 响应' })).not.toBeInTheDocument()
  })

  it('shows reasoning collapsed and toggles its accessible disclosure', async () => {
    const user = userEvent.setup()
    session.messages = [{ id: 'message-1:reasoning', kind: 'reasoning', content: '思考内容', collapsed: true }]
    render(<DebugPanel agentId="agent-1" token="token" />)
    const toggle = screen.getByRole('button', { name: /思考过程/ })
    expect(toggle).toHaveAttribute('aria-expanded', 'false')
    expect(toggle).toHaveAttribute('aria-controls', 'reasoning-content-message-1-reasoning')
    expect(toggle.querySelector('svg')).toHaveClass('lucide-chevron-right')
    await user.click(toggle)
    expect(toggle).toHaveAttribute('aria-expanded', 'true')
    expect(toggle.querySelector('svg')).toHaveClass('lucide-chevron-down')
    expect(screen.getByText('思考内容')).toBeInTheDocument()
    await user.click(toggle)
    expect(toggle).toHaveAttribute('aria-expanded', 'false')
  })

  it('does not render empty assistant completion rows', () => {
    session.messages = [{ id: 'model-run-1', kind: 'assistant', content: '', finishReason: 'stop', status: 'completed' }]
    render(<DebugPanel agentId="agent-1" token="token" />)
    expect(screen.queryByText('Agent')).not.toBeInTheDocument()
    expect(screen.queryByText('结束原因：stop')).not.toBeInTheDocument()
  })

  it('hides finish reasons that do not add information to assistant text', () => {
    session.messages = [{ id: 'message-1', kind: 'assistant', content: '现在是 12:00', finishReason: 'stop', status: 'completed' }]
    render(<DebugPanel agentId="agent-1" token="token" />)
    expect(screen.getByText('现在是 12:00')).toBeInTheDocument()
    expect(screen.queryByText('结束原因：stop')).not.toBeInTheDocument()
  })

  it('shows one loading tool row and expands completed details', async () => {
    const user = userEvent.setup()
    session.messages = [{ id: 'tool-call:call-1', kind: 'tool-call', callId: 'call-1', name: 'lookup', argumentsText: '{"city":"Shanghai"}', result: '20°C', status: 'completed' }]
    const { rerender } = render(<DebugPanel agentId="agent-1" token="token" />)
    expect(screen.getByText('lookup')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: '展开lookup详情' })).toHaveAttribute('aria-expanded', 'false')
    await user.click(screen.getByRole('button', { name: '展开lookup详情' }))
    expect(screen.getByText('{"city":"Shanghai"}')).toBeInTheDocument()
    expect(screen.getByText('20°C')).toBeInTheDocument()
    session.messages = [{ id: 'tool-call:call-1', kind: 'tool-call', callId: 'call-1', name: 'lookup', argumentsText: '{}', status: 'running' }]
    rerender(<DebugPanel agentId="agent-1" token="token" />)
    expect(screen.getByRole('status', { name: 'lookup运行中' })).toBeInTheDocument()
    expect(screen.getByRole('status', { name: 'lookup运行中' }).querySelector('svg')).toHaveClass('animate-spin')
  })

  it('does not render a separate tool result row', () => {
    session.messages = [{ id: 'tool-call:call-1', kind: 'tool-call', callId: 'call-1', name: 'lookup', argumentsText: '{}', result: 'ok', status: 'completed' }]
    render(<DebugPanel agentId="agent-1" token="token" />)
    expect(screen.queryByText('工具结果')).not.toBeInTheDocument()
  })

  it('shows a new waiting state on each turn until its first output arrives', () => {
    session.isRunning = true
    session.messages = [
      { id: 'human:1', kind: 'human', content: 'first' },
      { id: 'message-1', kind: 'assistant', content: 'previous answer', status: 'completed' },
      { id: 'human:2', kind: 'human', content: 'second' },
      { id: 'message-2', kind: 'assistant', content: '', status: 'streaming' },
    ]
    render(<DebugPanel agentId="agent-1" token="token" />)
    expect(screen.getByRole('status', { name: '正在等待 Agent 响应' })).toBeInTheDocument()
  })

  it('does not show waiting state after terminal completion', () => {
    session.messages = [{ id: 'status:1', kind: 'status', status: 'completed', content: '完成' }]
    render(<DebugPanel agentId="agent-1" token="token" />)
    expect(screen.queryByRole('status', { name: '正在等待 Agent 响应' })).not.toBeInTheDocument()
  })
})
