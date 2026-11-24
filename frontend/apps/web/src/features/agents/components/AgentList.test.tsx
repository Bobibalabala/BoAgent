import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'

import { AgentList } from './AgentList'
import { agentService } from '../services'

import type { Agent } from '../types'

vi.mock('@/shared/stores/auth', () => ({
  useAuthStore: (selector: (state: { accessToken: string }) => unknown) => selector({ accessToken: 'token' }),
}))

const agent: Agent = {
  agent_id: 'agent.1',
  owner_id: 'user.1',
  name: '客服助手',
  description: '处理客户问题',
  status: 'draft',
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
  published_name: '客服助手线上版',
  published_version_number: 3,
}

describe('AgentList', () => {
  it('renders Agent metadata and accessible edit action', () => {
    render(
      <MemoryRouter>
        <AgentList agents={[agent]} isLoading={false} onChanged={vi.fn(async () => undefined)} onError={vi.fn()} onSuccess={vi.fn()} viewMode="list" />
      </MemoryRouter>,
    )
    expect(screen.getAllByText('客服助手')).toHaveLength(1)
    expect(screen.getByText('客服助手线上版')).toBeInTheDocument()
    expect(screen.getByText('v3')).toBeInTheDocument()
    expect(screen.getAllByText('待发布')).toHaveLength(1)
    expect(screen.queryByText('模型')).not.toBeInTheDocument()
    expect(screen.queryByText('model.gpt')).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: '更多操作 客服助手' })).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: '编辑 客服助手' })).toBeInTheDocument()
    expect(screen.getByRole('switch', { name: '禁用 客服助手' })).toBeInTheDocument()
  })

  it('toggles an Agent through the enable action', async () => {
    const onChanged = vi.fn(async () => undefined)
    const onSuccess = vi.fn()
    vi.spyOn(agentService, 'setEnabled').mockResolvedValue({ ...agent, enabled: false })
    render(
      <MemoryRouter>
        <AgentList agents={[agent]} isLoading={false} onChanged={onChanged} onError={vi.fn()} onSuccess={onSuccess} viewMode="list" />
      </MemoryRouter>,
    )

    fireEvent.click(screen.getByRole('switch', { name: '禁用 客服助手' }))
    await waitFor(() => expect(agentService.setEnabled).toHaveBeenCalledWith('agent.1', false, 'token'))
    expect(onChanged).toHaveBeenCalledWith('toggle', 'agent.1', false)
    expect(onSuccess).toHaveBeenCalledWith('已禁用“客服助手”')
  })

  it('opens the editor when a card is clicked', () => {
    render(
      <MemoryRouter initialEntries={['/agents']}>
        <Routes>
          <Route path="/agents" element={<AgentList agents={[agent]} isLoading={false} onChanged={vi.fn(async () => undefined)} onError={vi.fn()} onSuccess={vi.fn()} viewMode="card" />} />
          <Route path="/agents/:agentId" element={<div>编辑页</div>} />
        </Routes>
      </MemoryRouter>,
    )

    fireEvent.click(screen.getByTestId('agent-card-agent.1'))
    expect(screen.getByText('编辑页')).toBeInTheDocument()
  })

  it('opens the editor when a card is activated via keyboard', () => {
    render(
      <MemoryRouter initialEntries={['/agents']}>
        <Routes>
          <Route path="/agents" element={<AgentList agents={[agent]} isLoading={false} onChanged={vi.fn(async () => undefined)} onError={vi.fn()} onSuccess={vi.fn()} viewMode="card" />} />
          <Route path="/agents/:agentId" element={<div>编辑页</div>} />
        </Routes>
      </MemoryRouter>,
    )

    const card = screen.getByTestId('agent-card-agent.1')
    card.focus()
    fireEvent.keyDown(card, { key: 'Enter' })
    expect(screen.getByText('编辑页')).toBeInTheDocument()
  })

  it('keeps card actions from triggering navigation', async () => {
    vi.spyOn(agentService, 'setEnabled').mockResolvedValue({ ...agent, enabled: false })
    render(
      <MemoryRouter initialEntries={['/agents']}>
        <Routes>
          <Route path="/agents" element={<AgentList agents={[agent]} isLoading={false} onChanged={vi.fn(async () => undefined)} onError={vi.fn()} onSuccess={vi.fn()} viewMode="card" />} />
          <Route path="/agents/:agentId" element={<div>编辑页</div>} />
        </Routes>
      </MemoryRouter>,
    )

    fireEvent.click(screen.getByRole('switch', { name: '禁用 客服助手' }))
    await waitFor(() => expect(agentService.setEnabled).toHaveBeenCalledWith('agent.1', false, 'token'))
    expect(screen.queryByText('编辑页')).not.toBeInTheDocument()
  })
})
