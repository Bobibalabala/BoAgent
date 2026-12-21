import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import type { DebugMessage, DebugUsage } from '../debug-types'
import { attachmentService } from '../attachment-service'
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
    attachments: [] as Array<{ localId: string; file: File; isUploading: boolean; metadata?: { file_id: string; session_id: string; filename: string; mime_type: string; size: number }; error?: string }>,
    addAttachments: vi.fn(),
    removeAttachment: vi.fn(),
    clear: vi.fn(),
    refresh: vi.fn(),
  },
}))

vi.mock('../attachment-service', () => ({
  attachmentService: {
    loadGeneratedImage: vi.fn().mockResolvedValue('blob:debug-image'),
    downloadGeneratedImage: vi.fn().mockResolvedValue(new Blob(['image'], { type: 'image/png' })),
    loadImage: vi.fn(),
  },
}))

vi.mock('../useDebugSession', () => ({
  useDebugSession: () => session,
}))
vi.mock('../useWorkspaceFiles', () => ({
  useWorkspaceFiles: () => ({ files: [], isLoading: false, error: null, selectedPath: null, previewUrl: null, previewText: null, refresh: vi.fn(), select: vi.fn(), download: vi.fn(), closePreview: vi.fn() }),
}))
vi.mock('./WorkspaceBrowser', () => ({ WorkspaceBrowser: () => <div aria-label="工作区文件" /> }))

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
    attachments: [],
    addAttachments: vi.fn(),
    removeAttachment: vi.fn(),
    clear: vi.fn(),
  })
}

describe('DebugPanel', () => {
  beforeEach(() => {
    resetSession()
    Object.defineProperty(URL, 'revokeObjectURL', { configurable: true, value: vi.fn() })
  })

  it('renders a download action for generated debug images', async () => {
    session.sessionId = 'debug-session-1'
    session.messages = [{ id: 'image:1', kind: 'image', turnId: 'turn-1', sessionId: 'debug-session-1', assetId: 'asset.1', filename: 'generated.png', mimeType: 'image/png' }]
    render(<DebugPanel agentId="agent-1" token="token" />)

    expect(await screen.findByRole('img', { name: 'generated.png' })).toHaveAttribute('src', 'blob:debug-image')
    expect(screen.getByRole('button', { name: '下载图片 generated.png' })).toBeInTheDocument()
    expect(vi.mocked(attachmentService.loadGeneratedImage)).toHaveBeenCalledWith('agent-1', 'debug-session-1', 'asset.1', 'token', 'debug')
  })

  it('previews pending debug images and releases the local object URL', async () => {
    const user = userEvent.setup()
    const createObjectURL = vi.fn(() => 'blob:debug-preview')
    const revokeObjectURL = vi.fn()
    Object.defineProperty(URL, 'createObjectURL', { configurable: true, value: createObjectURL })
    Object.defineProperty(URL, 'revokeObjectURL', { configurable: true, value: revokeObjectURL })
    session.attachments = [{
      localId: 'image-1',
      file: new File(['image'], 'diagram.png', { type: 'image/png' }),
      isUploading: true,
    }]

    const { unmount } = render(<DebugPanel agentId="agent-1" token="token" />)

    expect(await screen.findByRole('img', { name: '待发送图片：diagram.png' })).toHaveAttribute('src', 'blob:debug-preview')
    expect(screen.getByText('上传中…')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: '移除 diagram.png' })).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: '移除 diagram.png' }))
    expect(session.removeAttachment).toHaveBeenCalledWith('image-1')
    unmount()
    expect(revokeObjectURL).toHaveBeenCalledWith('blob:debug-preview')
  })

  it('keeps the local debug image preview when upload fails', () => {
    Object.defineProperty(URL, 'createObjectURL', { configurable: true, value: vi.fn(() => 'blob:failed-preview') })
    session.attachments = [{
      localId: 'image-1',
      file: new File(['image'], 'broken.png', { type: 'image/png' }),
      isUploading: false,
      error: '附件上传失败',
    }]

    render(<DebugPanel agentId="agent-1" token="token" />)

    expect(screen.getByRole('img', { name: '待发送图片：broken.png' })).toHaveAttribute('src', 'blob:failed-preview')
    expect(screen.getByText('上传失败')).toBeInTheDocument()
  })

  it('loads sent debug image attachments through the debug content route', async () => {
    vi.mocked(attachmentService.loadImage).mockResolvedValueOnce('blob:sent-debug-image')
    session.messages = [{
      id: 'human:1',
      kind: 'human',
      content: '请看这张图',
      attachments: [{ file_id: 'file.1', session_id: 'debug-session-1', filename: 'photo.png', mime_type: 'image/png', size: 10 }],
    }]

    render(<DebugPanel agentId="agent-1" token="token" />)

    expect(await screen.findByRole('img', { name: 'photo.png' })).toHaveAttribute('src', 'blob:sent-debug-image')
    expect(attachmentService.loadImage).toHaveBeenCalledWith('agent-1', 'debug-session-1', 'file.1', 'token', 'debug')
  })


  it('uses a text-only conversation/workspace selector and highlights the selected view', async () => {
    const user = userEvent.setup()
    render(<DebugPanel agentId="agent-1" token="token" />)
    const workspaceButton = screen.getByRole('button', { name: '工作区' })
    const selector = workspaceButton.parentElement
    expect(selector).not.toHaveClass('border')
    expect(selector).toHaveAttribute('role', 'group')
    expect(workspaceButton).toHaveClass('border-transparent')
    const conversationButton = screen.getByRole('button', { name: '对话' })
    expect(conversationButton).toHaveAttribute('aria-pressed', 'true')
    expect(conversationButton).toHaveClass('text-[var(--selected-text)]')
    expect(workspaceButton).toHaveAttribute('aria-pressed', 'false')
    expect(workspaceButton.querySelector('svg')).toBeNull()

    await user.click(workspaceButton)

    expect(workspaceButton).toHaveAttribute('aria-pressed', 'true')
    expect(workspaceButton).toHaveClass('text-[var(--selected-text)]')
  })

  it('hides the debug composer while the workspace view is active', async () => {
    const user = userEvent.setup()
    render(<DebugPanel agentId="agent-1" token="token" />)
    await user.click(screen.getByRole('button', { name: '工作区' }))

    expect(screen.queryByRole('textbox', { name: '调试消息' })).not.toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: '对话' }))
    expect(screen.getByRole('textbox', { name: '调试消息' })).toBeInTheDocument()
  })

  it('opens the workspace view and explains when the debug session is not established', async () => {
    const user = userEvent.setup()
    render(<DebugPanel agentId="agent-1" token="token" />)
    await user.click(screen.getByRole('button', { name: /工作区/ }))
    expect(screen.getByText('建立调试会话后可查看工作区文件')).toBeInTheDocument()
  })

  it('shows the workspace browser for an established debug session', async () => {
    const user = userEvent.setup()
    session.sessionId = 'debug-session-1'
    render(<DebugPanel agentId="agent-1" token="token" />)
    await user.click(screen.getByRole('button', { name: /工作区/ }))
    expect(screen.getByLabelText('工作区文件')).toBeInTheDocument()
  })

  it('disables adding a sixth attachment and allows removing pending attachments', async () => {
    const user = userEvent.setup()
    session.attachments = Array.from({ length: 5 }, (_, index) => ({
      localId: `local-${index}`,
      file: new File(['x'], `file-${index}.txt`, { type: 'text/plain' }),
      isUploading: false,
      metadata: {
        file_id: `file-${index}`,
        session_id: 'debugsession.1',
        filename: `file-${index}.txt`,
        mime_type: 'text/plain',
        size: 1,
      },
    }))
    render(<DebugPanel agentId="agent-1" token="token" />)
    expect(screen.getByRole('button', { name: '添加调试附件' })).toBeDisabled()
    await user.click(screen.getByRole('button', { name: '移除 file-0.txt' }))
    expect(session.removeAttachment).toHaveBeenCalledWith('local-0')
  })

  it('allows submitting an attachment-only debug turn', () => {
    session.attachments = [{
      localId: 'local-1',
      file: new File(['x'], 'note.txt', { type: 'text/plain' }),
      isUploading: false,
      metadata: {
        file_id: 'file-1',
        session_id: 'debugsession.1',
        filename: 'note.txt',
        mime_type: 'text/plain',
        size: 1,
      },
    }]
    render(<DebugPanel agentId="agent-1" token="token" />)
    expect(screen.getByRole('button', { name: '发送调试消息' })).toBeEnabled()
  })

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
  it('aligns the composer controls on one row with matching heights', () => {
    render(<DebugPanel agentId="agent-1" token="token" />)
    const input = screen.getByRole('textbox', { name: '调试消息' })
    const form = input.closest('form')
    const upload = screen.getByRole('button', { name: '添加调试附件' })
    const send = screen.getByRole('button', { name: '发送调试消息' })

    expect(form?.className).toContain('items-center')
    expect(form?.className).not.toContain('items-end')
    expect(input.className).toContain('min-h-11')
    expect(upload.className).toContain('h-11')
    expect(upload.className).toContain('w-11')
    expect(upload.className).toContain('shrink-0')
    expect(upload.querySelector('svg')).toHaveClass('lucide-file-plus-2')
    expect(send.className).toContain('h-11')
    expect(send.className).toContain('w-11')
    expect(send.className).toContain('shrink-0')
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

  it('shows reasoning expanded by default and allows collapsing during streaming', async () => {
    const user = userEvent.setup()
    session.messages = [{ id: 'message-1:reasoning', kind: 'reasoning', content: '思考内容', collapsed: true }]
    render(<DebugPanel agentId="agent-1" token="token" />)
    const toggle = screen.getByRole('button', { name: /收起思考过程/ })
    expect(toggle).toHaveAttribute('aria-expanded', 'true')
    expect(toggle).toHaveAttribute('aria-controls', 'reasoning-content-message-1-reasoning')
    expect(toggle.querySelector('svg')).toHaveClass('lucide-chevron-down')
    expect(screen.getByText('思考内容')).toBeInTheDocument()
    await user.click(toggle)
    expect(screen.getByRole('button', { name: /展开思考过程/ })).toHaveAttribute('aria-expanded', 'false')
    expect(screen.queryByText('思考内容')).not.toBeInTheDocument()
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
