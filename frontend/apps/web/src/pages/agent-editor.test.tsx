import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import userEvent from '@testing-library/user-event'

import { AgentEditorPage } from './agent-editor'

vi.mock('@/shared/stores/auth', () => ({
  useAuthStore: (selector: (state: { accessToken: string }) => unknown) => selector({ accessToken: 'token' }),
}))

vi.mock('@/features/agents/services', () => ({
  agentService: {
    listModels: vi.fn(async () => ({ items: [{ model_id: 'model.1', provider: 'openai', model_kind: 'chat', model_name: 'gpt', model_alias: 'GPT', description: null, enabled: true }] })),
  },
  agentResourceService: { list: vi.fn(async () => []), searchTools: vi.fn(async () => ({ items: [], total: 0, implementationAvailableById: new Map() })) },
}))

describe('AgentEditorPage', () => {
  it('renders model selection and structured configuration controls for a new Agent', async () => {
    render(<MemoryRouter initialEntries={['/agents/new']}><AgentEditorPage /></MemoryRouter>)
    expect(screen.getAllByText('Agent 类型')).toHaveLength(2)
    expect(screen.getByText('ReAct Agent')).toBeInTheDocument()
    expect(screen.getByText('Temperature')).toBeInTheDocument()
    expect(screen.getByText('最大迭代次数')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: '保存' })).toBeDisabled()
    expect(screen.queryByText('模型参数（JSON 对象）')).not.toBeInTheDocument()
  })

  it('uses model name when the alias is empty', async () => {
    const { agentService } = await import('@/features/agents/services')
    vi.mocked(agentService.listModels).mockResolvedValueOnce({ items: [{ model_id: 'model.2', provider: 'openai', model_kind: 'chat', model_name: 'gpt-fallback', model_alias: '', description: null, enabled: true }] })
    render(<MemoryRouter initialEntries={['/agents/new']}><AgentEditorPage /></MemoryRouter>)
    expect(await screen.findByRole('option', { name: 'gpt-fallback' })).toBeInTheDocument()
  })

  it('uses the Thinking switch and disables effort while off', async () => {
    const user = userEvent.setup()
    render(<MemoryRouter initialEntries={['/agents/new']}><AgentEditorPage /></MemoryRouter>)
    const thinkingSwitch = await screen.findByRole('switch', { name: '启用 Thinking' })
    expect(screen.getByLabelText('Thinking 强度')).toBeDisabled()
    await user.click(thinkingSwitch)
    expect(thinkingSwitch).toHaveAttribute('aria-checked', 'true')
    expect(screen.getByLabelText('Thinking 强度')).toBeEnabled()
  })

  it('keeps the configuration navigation separate from the scrolling form', () => {
    const { container } = render(<MemoryRouter initialEntries={['/agents/new']}><AgentEditorPage /></MemoryRouter>)
    const navigation = screen.getByRole('navigation', { name: 'Agent 配置导航' })
    const form = container.querySelector('#agent-editor')
    const editor = container.querySelector('.agent-editor')
    const workspace = container.querySelector('.agent-editor__workspace')
    expect(navigation.className).toContain('lg:sticky')
    expect(form?.className).toContain('overflow-y-auto')
    expect(form?.className).toContain('overflow-x-hidden')
    expect(editor?.className).toContain('lg:h-full')
    expect(workspace?.className).toContain('overflow-hidden')
    expect(workspace?.className).toContain('lg:grid-cols-')
  })

  it('renders the Chinese system prompt template for a new Agent', () => {
    render(<MemoryRouter initialEntries={['/agents/new']}><AgentEditorPage /></MemoryRouter>)
    expect((screen.getByLabelText('系统提示词') as HTMLTextAreaElement).value).toContain('你是一个可靠、专业的 AI Agent')
  })
})
