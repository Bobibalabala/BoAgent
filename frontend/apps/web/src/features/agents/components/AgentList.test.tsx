import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'

import { AgentList } from './AgentList'

import type { Agent } from '../types'

const agent: Agent = {
  agent_id: 'agent.1',
  owner_id: 'user.1',
  name: '客服助手',
  description: '处理客户问题',
  status: 'draft',
  agent_type: 'react',
  model_id: 'model.gpt',
  model_config: {},
  agent_config: {},
  system_prompt: null,
  tool_ids: [],
  mcp_ids: [],
  skill_ids: [],
  created_at: 1,
  updated_at: 1,
}

describe('AgentList', () => {
  it('renders Agent metadata and accessible edit action', () => {
    render(
      <MemoryRouter>
        <AgentList agents={[agent]} isLoading={false} onChanged={vi.fn(async () => undefined)} onError={vi.fn()} onSuccess={vi.fn()} viewMode="list" />      </MemoryRouter>,
    )
    expect(screen.getAllByText('客服助手')).toHaveLength(1)
    expect(screen.getAllByText('草稿')).toHaveLength(1)
    expect(screen.getByRole('button', { name: '编辑 客服助手' })).toBeInTheDocument()
  })
})
