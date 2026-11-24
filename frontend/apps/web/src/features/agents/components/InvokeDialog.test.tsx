import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import { InvokeDialog } from './InvokeDialog'
import type { Agent } from '../types'

const agent: Agent = {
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
}

describe('InvokeDialog', () => {
  it('opens the published H5 page in a new tab', () => {
    const open = vi.spyOn(window, 'open').mockImplementation(() => null)
    render(<InvokeDialog agent={agent} open onOpenChange={vi.fn()} />)

    fireEvent.click(screen.getByRole('button', { name: /H5 对话/ }))

    expect(open).toHaveBeenCalledWith('/chat/agent.1', '_blank', 'noopener,noreferrer')
  })

  it('shows a safe curl template without the real token', async () => {
    const writeText = vi.fn().mockResolvedValue(undefined)
    Object.assign(navigator, { clipboard: { writeText } })
    render(<InvokeDialog agent={agent} open onOpenChange={vi.fn()} />)

    fireEvent.click(screen.getByRole('button', { name: /API 调用/ }))
    expect(screen.getAllByText(/ACCESS_TOKEN/).length).toBeGreaterThan(0)
    expect(screen.queryByText('token')).not.toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: '复制 cURL' }))
    await waitFor(() => expect(writeText).toHaveBeenCalled())
    expect(String(writeText.mock.calls[0]?.[0])).toContain('<ACCESS_TOKEN>')
  })

  it('blocks invocation when the Agent is not published', () => {
    render(<InvokeDialog agent={{ ...agent, published_version: null }} open onOpenChange={vi.fn()} />)

    expect(screen.getByRole('alert')).toHaveTextContent('已启用并完成发布')
    expect(screen.getByRole('button', { name: /H5 对话/ })).toBeDisabled()
  })
})
