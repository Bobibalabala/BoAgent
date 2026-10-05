import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'

import { AgentEditorPage } from './agent-editor'

vi.mock('@/shared/stores/auth', () => ({
  useAuthStore: (selector: (state: { accessToken: string }) => unknown) => selector({ accessToken: 'token' }),
}))

vi.mock('@/features/agents/services', () => ({
  agentService: {
    listModels: vi.fn(async () => ({ items: [{ model_id: 'model.1', provider: 'openai', model_kind: 'chat', model_name: 'gpt', model_alias: 'GPT', description: null, enabled: true }] })),
  },
  agentResourceService: { list: vi.fn(async () => []) },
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
})
