import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'

import type { DebugMessage } from '@/features/agents/debug-types'
import { ChatPage } from './chat'

const mockAttachmentService = vi.hoisted(() => ({
  loadGeneratedImage: vi.fn().mockResolvedValue('blob:generated-image'),
  upload: vi.fn(),
  loadImage: vi.fn().mockResolvedValue('blob:attachment'),
}))

const mockPublishedSession = vi.hoisted(() => ({
  messages: [] as DebugMessage[],
  sessionId: null as string | null,
  attachments: [] as Array<{ localId: string; file: File; isUploading: boolean; error?: string; metadata?: { file_id: string; session_id: string; filename: string; mime_type: string; size: number } }>,
  input: '',
  isRunning: false,
  error: null,
  clear: vi.fn(),
  addAttachments: vi.fn(),
  sendMessage: vi.fn(),
  setInput: vi.fn(),
  removeAttachment: vi.fn(),
  cancel: vi.fn(),
}))

vi.mock('@/features/agents/usePublishedSession', () => ({
  usePublishedSession: () => mockPublishedSession,
}))

vi.mock('@/components/layout/ThemeToggle', () => ({
  ThemeToggle: () => <button type="button" aria-label="切换到亮色主题" />,
}))

vi.mock('@/shared/stores/auth', () => ({
  useAuthStore: (selector: (state: { accessToken: string }) => unknown) => selector({ accessToken: 'token' }),
}))

vi.mock('@/features/agents/attachment-service', () => ({
  attachmentService: mockAttachmentService,
}))

vi.mock('@/features/agents/services', () => ({
  agentService: {
    get: vi.fn().mockResolvedValue({
      agent_id: 'agent.1',
      owner_id: 'user.1',
      name: '客服助手',
      description: '处理客户问题',
      status: 'published',
      enabled: true,
      agent_type: 'react',
      model_config: { models: { chat: { model_id: 'model.gpt', config: {} } } },
      agent_config: {},
      prompt: { system: null, developer: null },
      tool_ids: [],
      mcp_bindings: [],
      skill_ids: [],
      created_at: 1,
      updated_at: 1,
      published_version: 'version.1',
    }),
  },
}))

describe('ChatPage', () => {
  it('renders the published Agent conversation shell', async () => {
    mockPublishedSession.messages = []
    URL.revokeObjectURL ??= vi.fn()

    render(<MemoryRouter initialEntries={['/chat/agent.1']}><Routes><Route path="/chat/:agentId" element={<ChatPage />} /></Routes></MemoryRouter>)

    expect(await screen.findByText('客服助手')).toBeInTheDocument()
    const themeButton = screen.getByRole('button', { name: '切换到亮色主题' })
    const newSessionButton = screen.getByRole('button', { name: '新会话' })
    expect(themeButton.parentElement).toBe(newSessionButton.parentElement)
    expect(themeButton.compareDocumentPosition(newSessionButton) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    const conversationTab = screen.getByRole('button', { name: '对话' })
    const workspaceTab = screen.getByRole('button', { name: '工作区' })
    expect(conversationTab).toHaveAttribute('aria-pressed', 'true')
    expect(conversationTab).toHaveClass('text-[var(--selected-text)]')
    expect(workspaceTab.querySelector('svg')).toBeNull()
    expect(workspaceTab.parentElement).not.toHaveClass('border')
    expect(workspaceTab.parentElement).toHaveAttribute('role', 'group')
    expect(workspaceTab).toHaveClass('border-transparent')
    expect(screen.getByRole('textbox', { name: '对话消息' })).toBeInTheDocument()

    fireEvent.click(workspaceTab)
    expect(screen.queryByRole('textbox', { name: '对话消息' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: '添加附件' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: '发送消息' })).not.toBeInTheDocument()

    fireEvent.click(conversationTab)
    expect(screen.getByRole('textbox', { name: '对话消息' })).toBeInTheDocument()
  })

  it('keeps long assistant output inside a scrollable conversation viewport', async () => {
    const { agentService } = await import('@/features/agents/services')
    vi.mocked(agentService.get).mockResolvedValue({
      agent_id: 'agent.1', owner_id: 'user.1', name: '客服助手', description: '处理客户问题', status: 'published', enabled: true,
      agent_type: 'react', model_config: { models: { chat: { model_id: 'model.gpt', config: {} } } }, agent_config: {}, prompt: { system: null, developer: null },
      tool_ids: [], mcp_bindings: [], skill_ids: [], created_at: 1, updated_at: 1, published_version: 'version.1',
    })
    URL.revokeObjectURL ??= vi.fn()
    const longOutput = `${'longword'.repeat(100)}\n\n\`\`\`txt\n${'code-line\n'.repeat(100)}\n\`\`\``
    mockPublishedSession.messages = [{
      id: 'assistant.1',
      kind: 'assistant',
      content: longOutput,
      status: 'completed',
    }]
    const { container } = render(<MemoryRouter initialEntries={['/chat/agent.1']}><Routes><Route path="/chat/:agentId" element={<ChatPage />} /></Routes></MemoryRouter>)

    expect(await screen.findByText('客服助手')).toBeInTheDocument()
    const viewport = screen.getByRole('log')
    const main = container.querySelector('main')
    expect(main).toHaveClass('h-screen', 'overflow-hidden')
    expect(viewport).toHaveClass('min-h-0', 'overflow-y-auto', 'sm:w-[80vw]')
    expect(viewport.querySelector('.max-w-\\[80\\%\\]')).toHaveClass('overflow-hidden')
    expect(screen.getByRole('button', { name: '添加附件' })).toHaveClass('h-10', 'w-10')
    expect(screen.getByRole('button', { name: '添加附件' }).querySelector('svg')).toHaveClass('lucide-file-plus-2')
    expect(screen.getByRole('textbox', { name: '对话消息' })).toHaveClass('h-10', 'min-h-0')
    expect(screen.getByRole('button', { name: '发送消息' })).toHaveClass('h-10', 'w-10')
    expect(viewport.querySelector('pre')).not.toBeNull()
    mockPublishedSession.messages = []
  })

  it('renders published reasoning expanded before the assistant answer', async () => {
    const { agentService } = await import('@/features/agents/services')
    vi.mocked(agentService.get).mockResolvedValue({
      agent_id: 'agent.1', owner_id: 'user.1', name: '客服助手', description: '处理客户问题', status: 'published', enabled: true,
      agent_type: 'react', model_config: { models: { chat: { model_id: 'model.gpt', config: {} } } }, agent_config: {}, prompt: { system: null, developer: null },
      tool_ids: [], mcp_bindings: [], skill_ids: [], created_at: 1, updated_at: 1, published_version: 'version.1',
    })
    mockPublishedSession.messages = [
      { id: 'assistant.1:reasoning', kind: 'reasoning', content: '先分析问题。', collapsed: true },
      { id: 'assistant.1', kind: 'assistant', content: '答案是 42。', status: 'completed' },
    ]

    render(<MemoryRouter initialEntries={['/chat/agent.1']}><Routes><Route path="/chat/:agentId" element={<ChatPage />} /></Routes></MemoryRouter>)

    expect(await screen.findByText('客服助手')).toBeInTheDocument()
    const toggle = screen.getByRole('button', { name: '收起思考过程' })
    expect(toggle).toHaveAttribute('aria-expanded', 'true')
    expect(toggle.compareDocumentPosition(screen.getByText('答案是 42。')) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    expect(screen.getByText('先分析问题。')).toBeInTheDocument()
    fireEvent.click(toggle)
    expect(screen.getByRole('button', { name: '展开思考过程' })).toHaveAttribute('aria-expanded', 'false')
    expect(screen.queryByText('先分析问题。')).not.toBeInTheDocument()
    mockPublishedSession.messages = []
  })

  it('keeps the latest thinking visible while the conversation is near the bottom', async () => {
    const { agentService } = await import('@/features/agents/services')
    vi.mocked(agentService.get).mockResolvedValue({
      agent_id: 'agent.1', owner_id: 'user.1', name: '客服助手', description: '处理客户问题', status: 'published', enabled: true,
      agent_type: 'react', model_config: { models: { chat: { model_id: 'model.gpt', config: {} } } }, agent_config: {}, prompt: { system: null, developer: null },
      tool_ids: [], mcp_bindings: [], skill_ids: [], created_at: 1, updated_at: 1, published_version: 'version.1',
    })
    mockPublishedSession.messages = [{ id: 'assistant.1:reasoning', kind: 'reasoning', content: '第一段', collapsed: true }]
    const { rerender } = render(<MemoryRouter initialEntries={['/chat/agent.1']}><Routes><Route path="/chat/:agentId" element={<ChatPage />} /></Routes></MemoryRouter>)
    const viewport = screen.getByRole('log')
    Object.defineProperties(viewport, {
      scrollHeight: { configurable: true, value: 500 },
      scrollTop: { configurable: true, writable: true, value: 440 },
      clientHeight: { configurable: true, value: 100 },
    })
    const scrollTo = vi.spyOn(viewport, 'scrollTo').mockImplementation(() => undefined)
    fireEvent.scroll(viewport)
    mockPublishedSession.messages = [{ id: 'assistant.1:reasoning', kind: 'reasoning', content: '第一段第二段', collapsed: true }]
    rerender(<MemoryRouter initialEntries={['/chat/agent.1']}><Routes><Route path="/chat/:agentId" element={<ChatPage />} /></Routes></MemoryRouter>)
    await waitFor(() => expect(scrollTo).toHaveBeenCalledWith({ top: 500, behavior: 'auto' }))
    mockPublishedSession.messages = []
  })

  it('does not render an empty published reasoning message', async () => {
    const { agentService } = await import('@/features/agents/services')
    vi.mocked(agentService.get).mockResolvedValue({
      agent_id: 'agent.1', owner_id: 'user.1', name: '客服助手', description: '处理客户问题', status: 'published', enabled: true,
      agent_type: 'react', model_config: { models: { chat: { model_id: 'model.gpt', config: {} } } }, agent_config: {}, prompt: { system: null, developer: null },
      tool_ids: [], mcp_bindings: [], skill_ids: [], created_at: 1, updated_at: 1, published_version: 'version.1',
    })
    mockPublishedSession.messages = [{ id: 'assistant.1:reasoning', kind: 'reasoning', content: '', collapsed: true }]

    render(<MemoryRouter initialEntries={['/chat/agent.1']}><Routes><Route path="/chat/:agentId" element={<ChatPage />} /></Routes></MemoryRouter>)

    expect(await screen.findByText('客服助手')).toBeInTheDocument()
    expect(screen.queryByText('思考过程')).not.toBeInTheDocument()
    mockPublishedSession.messages = []
  })

  it('shows image previews and removable filenames for pending attachments', async () => {
    const { agentService } = await import('@/features/agents/services')
    vi.mocked(agentService.get).mockResolvedValue({
      agent_id: 'agent.1', owner_id: 'user.1', name: '客服助手', description: '处理客户问题', status: 'published', enabled: true,
      agent_type: 'react', model_config: { models: { chat: { model_id: 'model.gpt', config: {} } } }, agent_config: {}, prompt: { system: null, developer: null },
      tool_ids: [], mcp_bindings: [], skill_ids: [], created_at: 1, updated_at: 1, published_version: 'version.1',
    })
    const createObjectURL = vi.fn(() => 'blob:attachment-preview')
    URL.createObjectURL = createObjectURL
    URL.revokeObjectURL ??= vi.fn()
    mockPublishedSession.attachments = [
      { localId: 'image.1', file: new File(['image'], 'diagram.png', { type: 'image/png' }), isUploading: true },
      { localId: 'file.1', file: new File(['text'], 'notes.txt', { type: 'text/plain' }), isUploading: false, metadata: { file_id: 'file.1', session_id: 'session.1', filename: 'notes.txt', mime_type: 'text/plain', size: 4 } },
    ]
    render(<MemoryRouter initialEntries={['/chat/agent.1']}><Routes><Route path="/chat/:agentId" element={<ChatPage />} /></Routes></MemoryRouter>)

    const imagePreview = screen.getByAltText('待发送图片：diagram.png')
    expect(imagePreview).toHaveAttribute('src', 'blob:attachment-preview')
    expect(imagePreview.compareDocumentPosition(screen.getByText('diagram.png')) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    expect(screen.getByText('notes.txt')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: '移除 diagram.png' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: '移除 notes.txt' })).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: '移除 notes.txt' }))
    expect(mockPublishedSession.removeAttachment).toHaveBeenCalledWith('file.1')
    mockPublishedSession.attachments = []
  })

  it('loads sent uploaded images through the attachment content service', async () => {
    const { agentService } = await import('@/features/agents/services')
    vi.mocked(agentService.get).mockResolvedValue({
      agent_id: 'agent.1', owner_id: 'user.1', name: '客服助手', description: null, status: 'published', enabled: true,
      agent_type: 'react', model_config: { models: { chat: { model_id: 'model.gpt', config: {} } } }, agent_config: {}, prompt: { system: null, developer: null },
      tool_ids: [], mcp_bindings: [], skill_ids: [], created_at: 1, updated_at: 1, published_version: 'version.1',
    })
    mockPublishedSession.sessionId = 'session.1'
    mockPublishedSession.messages = [{
      id: 'human:turn-1',
      kind: 'human',
      content: '图片',
      attachments: [{ file_id: 'file.1', session_id: 'session.1', filename: 'photo.png', mime_type: 'image/png', size: 10 }],
    }]
    vi.mocked(mockAttachmentService.loadImage).mockResolvedValueOnce('blob:uploaded-image')

    render(<MemoryRouter initialEntries={['/chat/agent.1']}><Routes><Route path="/chat/:agentId" element={<ChatPage />} /></Routes></MemoryRouter>)

    expect(await screen.findByRole('img', { name: 'photo.png' })).toHaveAttribute('src', 'blob:uploaded-image')
    expect(mockAttachmentService.loadImage).toHaveBeenCalledWith('agent.1', 'session.1', 'file.1', 'token')
    mockPublishedSession.messages = []
    mockPublishedSession.sessionId = null
  })


  it('shows the running state for an in-progress tool call', async () => {
    const { agentService } = await import('@/features/agents/services')
    vi.mocked(agentService.get).mockResolvedValue({
      agent_id: 'agent.1', owner_id: 'user.1', name: '客服助手', description: null, status: 'published', enabled: true,
      agent_type: 'react', model_config: { models: { chat: { model_id: 'model.gpt', config: {} } } }, agent_config: {}, prompt: { system: null, developer: null },
      tool_ids: [], mcp_bindings: [], skill_ids: [], created_at: 1, updated_at: 1, published_version: 'version.1',
    })
    mockPublishedSession.messages = [{
      id: 'tool-call:turn-1:call-1',
      kind: 'tool-call',
      turnId: 'turn-1',
      callId: 'call-1',
      name: 'image_generation',
      argumentsText: '{"prompt":"一只兔子"}',
      status: 'running',
    }]
    render(<MemoryRouter initialEntries={['/chat/agent.1']}><Routes><Route path="/chat/:agentId" element={<ChatPage />} /></Routes></MemoryRouter>)

    expect(await screen.findByText('执行中')).toBeInTheDocument()
    mockPublishedSession.messages = []
  })


  it('shows the running state for an in-progress image editing tool call', async () => {
    const { agentService } = await import('@/features/agents/services')
    vi.mocked(agentService.get).mockResolvedValue({
      agent_id: 'agent.1', owner_id: 'user.1', name: '修图助手', description: null, status: 'published', enabled: true,
      agent_type: 'react', model_config: { models: { chat: { model_id: 'model.gpt', config: {} } } }, agent_config: {}, prompt: { system: null, developer: null },
      tool_ids: [], mcp_bindings: [], skill_ids: [], created_at: 1, updated_at: 1, published_version: 'version.1',
    })
    mockPublishedSession.messages = [{
      id: 'tool-call:turn-1:call-edit',
      kind: 'tool-call',
      turnId: 'turn-1',
      callId: 'call-edit',
      name: 'image_editing',
      argumentsText: '{"source_image_id":"asset.1","prompt":"改成蓝色背景"}',
      status: 'running',
    }]
    render(<MemoryRouter initialEntries={['/chat/agent.1']}><Routes><Route path="/chat/:agentId" element={<ChatPage />} /></Routes></MemoryRouter>)

    expect(await screen.findByText('执行中')).toBeInTheDocument()
    expect(screen.getByText('工具：image_editing')).toBeInTheDocument()
    mockPublishedSession.messages = []
  })
  it('renders generated image messages in the published conversation', async () => {
    const { attachmentService } = await import('@/features/agents/attachment-service')
    vi.mocked(attachmentService.loadGeneratedImage).mockResolvedValueOnce('blob:generated-image')
    const { agentService } = await import('@/features/agents/services')
    vi.mocked(agentService.get).mockResolvedValue({
      agent_id: 'agent.1', owner_id: 'user.1', name: '客服助手', description: '处理客户问题', status: 'published', enabled: true,
      agent_type: 'react', model_config: { models: { chat: { model_id: 'model.gpt', config: {} } } }, agent_config: {}, prompt: { system: null, developer: null },
      tool_ids: [], mcp_bindings: [], skill_ids: [], created_at: 1, updated_at: 1, published_version: 'version.1',
    })
    mockPublishedSession.sessionId = 'session.1'
    mockPublishedSession.messages = [{
      id: 'image:turn-1:asset.1',
      kind: 'image',
      turnId: 'turn-1',
      sessionId: 'session.1',
      assetId: 'asset.1',
      filename: 'generated.png',
      mimeType: 'image/png',
    }]
    const createObjectURL = vi.fn(() => 'blob:generated-image')
    URL.createObjectURL = createObjectURL
    URL.revokeObjectURL ??= vi.fn()
    render(<MemoryRouter initialEntries={['/chat/agent.1']}><Routes><Route path="/chat/:agentId" element={<ChatPage />} /></Routes></MemoryRouter>)

    expect(await screen.findByText('客服助手')).toBeInTheDocument()
    expect(await screen.findByAltText('generated.png')).toHaveAttribute('src', 'blob:generated-image')
    expect(screen.getByText('生成图片')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: '下载图片 generated.png' })).toBeInTheDocument()
    mockPublishedSession.messages = []
    mockPublishedSession.sessionId = null
  })


  it('loads an unavailable Agent error without exposing private configuration', async () => {
    mockPublishedSession.messages = []
    URL.revokeObjectURL ??= vi.fn()
    const { agentService } = await import('@/features/agents/services')
    vi.mocked(agentService.get).mockRejectedValueOnce(new Error('Agent 不存在'))
    render(<MemoryRouter initialEntries={['/chat/agent.2']}><Routes><Route path="/chat/:agentId" element={<ChatPage />} /></Routes></MemoryRouter>)

    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('Agent 不存在'))
    expect(screen.queryByText('model.gpt')).not.toBeInTheDocument()
  })
})
