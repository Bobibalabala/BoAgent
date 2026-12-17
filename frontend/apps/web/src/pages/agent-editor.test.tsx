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
    listModels: vi.fn(async () => ({ items: [
      { model_id: 'model.1', provider: 'openai', model_kind: 'chat', model_name: 'gpt', model_alias: 'GPT', description: null, enabled: true },
      { model_id: 'model.image', provider: 'openai_compatible', model_kind: 'image', model_name: 'image-model', model_alias: 'Image Model', description: null, enabled: true, confirmed_capabilities: { operations: [{ name: 'image_generation', input_modalities: ['text'], output_modalities: ['image'] }] } },
    ] })),
  },
  agentResourceService: { list: vi.fn(async () => []), searchTools: vi.fn(async () => ({ items: [], total: 0, implementationAvailableById: new Map() })) },
}))

describe('AgentEditorPage', () => {
  it('renders chat and optional image model selectors', async () => {
    render(<MemoryRouter initialEntries={['/agents/new']}><AgentEditorPage /></MemoryRouter>)
    expect(await screen.findByRole('option', { name: 'GPT' })).toBeInTheDocument()
    expect(screen.getByRole('combobox', { name: 'Chat 模型 *' })).toBeRequired()
    expect(screen.getByRole('combobox', { name: '生图模型' })).toBeInTheDocument()
    expect(screen.queryByLabelText('图片尺寸')).not.toBeInTheDocument()
    expect(screen.getByLabelText('Temperature')).toHaveValue(0.7)
    expect(screen.getByLabelText('Top P')).toHaveValue(0.9)
    expect(screen.getByLabelText('最大输出 Token')).toHaveValue(4096)
    expect(screen.getByRole('button', { name: '保存' })).toBeDisabled()
  })

  it('requires selecting a chat model before saving', async () => {
    const user = userEvent.setup()
    render(<MemoryRouter initialEntries={['/agents/new']}><AgentEditorPage /></MemoryRouter>)
    await screen.findByRole('option', { name: 'GPT' })
    await user.type(screen.getByLabelText('名称 *'), 'Assistant')
    await user.selectOptions(screen.getByRole('combobox', { name: 'Chat 模型 *' }), 'model.1')
    expect(screen.getByRole('button', { name: '保存' })).toBeEnabled()
  })

  it('updates image role without altering the selected chat role', async () => {
    const user = userEvent.setup()
    render(<MemoryRouter initialEntries={['/agents/new']}><AgentEditorPage /></MemoryRouter>)
    await screen.findByRole('option', { name: 'Image Model' })
    await user.selectOptions(screen.getByRole('combobox', { name: 'Chat 模型 *' }), 'model.1')
    await user.selectOptions(screen.getByRole('combobox', { name: '生图模型' }), 'model.image')
    expect(screen.getByRole('combobox', { name: 'Chat 模型 *' })).toHaveValue('model.1')
    expect(screen.getByLabelText('图片尺寸')).toHaveValue('1024x1024')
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
    expect(navigation.className).toContain('lg:sticky')
    expect(form?.className).toContain('overflow-y-auto')
    expect(form?.className).toContain('overflow-x-hidden')
  })

  it('renders the Chinese system prompt template for a new Agent', () => {
    render(<MemoryRouter initialEntries={['/agents/new']}><AgentEditorPage /></MemoryRouter>)
    expect((screen.getByLabelText('系统提示词') as HTMLTextAreaElement).value).toContain('你是一个可靠、专业的 AI Agent')
  })
})
