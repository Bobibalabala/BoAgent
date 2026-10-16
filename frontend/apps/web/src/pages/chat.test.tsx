import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'

import { ChatPage } from './chat'

vi.mock('@/shared/stores/auth', () => ({
  useAuthStore: (selector: (state: { accessToken: string }) => unknown) => selector({ accessToken: 'token' }),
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
      model_id: 'model.gpt',
      model_config: {},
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
    render(<MemoryRouter initialEntries={['/chat/agent.1']}><Routes><Route path="/chat/:agentId" element={<ChatPage />} /></Routes></MemoryRouter>)

    expect(await screen.findByText('客服助手')).toBeInTheDocument()
    expect(screen.getAllByText(/已发布版本/).length).toBeGreaterThan(0)
    expect(screen.getByRole('textbox', { name: '对话消息' })).toBeInTheDocument()
  })

  it('loads an unavailable Agent error without exposing private configuration', async () => {
    const { agentService } = await import('@/features/agents/services')
    vi.mocked(agentService.get).mockRejectedValueOnce(new Error('Agent 不存在'))
    render(<MemoryRouter initialEntries={['/chat/agent.2']}><Routes><Route path="/chat/:agentId" element={<ChatPage />} /></Routes></MemoryRouter>)

    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('Agent 不存在'))
    expect(screen.queryByText('model.gpt')).not.toBeInTheDocument()
  })
})
