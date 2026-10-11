import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { AgentToolPicker } from './AgentToolPicker'

const { searchTools } = vi.hoisted(() => ({ searchTools: vi.fn() }))

vi.mock('@/features/agents/services', () => ({
  agentResourceService: { searchTools },
}))

function toolPage(items: Array<{ id: string; name: string; available: boolean }>, total = items.length) {
  return {
    items: items.map((item) => ({ ...item, description: '工具描述' })),
    total,
    implementationAvailableById: new Map(items.map((item) => [item.id, item.available])),
  }
}

describe('AgentToolPicker', () => {
  beforeEach(() => {
    searchTools.mockReset()
    searchTools.mockResolvedValue(toolPage([
      { id: 'tool.available', name: '可绑定工具', available: true },
      { id: 'tool.unavailable', name: '不可用工具', available: false },
    ], 8))
  })

  it('allows binding an available tool and disables an unavailable unbound tool', async () => {
    const user = userEvent.setup()
    const onChange = vi.fn()
    render(<AgentToolPicker selected={[]} token="token" onChange={onChange} />)

    const available = await screen.findByRole('checkbox', { name: '绑定 可绑定工具' })
    const unavailable = screen.getByRole('checkbox', { name: '绑定 不可用工具' })
    expect(available).toBeEnabled()
    expect(unavailable).toBeDisabled()
    await user.click(available)
    expect(onChange).toHaveBeenCalledWith(['tool.available'])
  })

  it('allows unbinding an unavailable tool that is already bound', async () => {
    const user = userEvent.setup()
    const onChange = vi.fn()
    render(<AgentToolPicker selected={['tool.unavailable']} token="token" onChange={onChange} />)

    const unavailable = await screen.findByRole('checkbox', { name: '解除绑定 不可用工具' })
    expect(unavailable).toBeEnabled()
    await user.click(unavailable)
    expect(onChange).toHaveBeenCalledWith([])
  })

  it('sends keyword, page and page size for remote searches', async () => {
    render(<AgentToolPicker selected={[]} token="token" onChange={vi.fn()} />)
    await screen.findByRole('checkbox', { name: '绑定 可绑定工具' })
    fireEvent.change(screen.getByRole('textbox', { name: '搜索工具' }), { target: { value: 'weather' } })

    await waitFor(() => expect(searchTools).toHaveBeenLastCalledWith(
      { keyword: 'weather', page: 1, page_size: 50 },
      'token',
    ))
  })

  it('reports bound count and permits removing a selected ID missing from search results', async () => {
    const user = userEvent.setup()
    const onChange = vi.fn()
    render(<AgentToolPicker selected={['tool.missing']} token="token" onChange={onChange} />)

    expect(await screen.findByText('已绑定 1 个工具')).toBeInTheDocument()
    const removeMissing = screen.getByRole('button', { name: /tool\.missing/ })
    expect(removeMissing).toBeInTheDocument()
    await user.click(removeMissing)
    expect(onChange).toHaveBeenCalledWith([])
  })
})
