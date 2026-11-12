import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { IndexPage } from './index'

const { stats } = vi.hoisted(() => ({ stats: vi.fn() }))

vi.mock('@/features/agents/services', () => ({ agentService: { stats } }))
vi.mock('@/shared/stores/auth', () => ({
  useAuthStore: (selector: (state: { accessToken: string }) => unknown) => selector({ accessToken: 'token' }),
}))

function dashboard(overrides: Record<string, unknown> = {}) {
  return {
    agent_total: 12,
    agent_running: 5,
    agent_enabled: 8,
    enabled_percent: 67,
    turn_total: 1234,
    status_counts: { draft: 4, published: 5, archived: 3 },
    recent_agents: [
      {
        agent_id: 'agent.support',
        name: '客服助手',
        description: '处理常见问题',
        status: 'draft',
        enabled: true,
        published_version: 'version.1',
        updated_at: 10,
        turn_count: 42,
      },
    ],
    ...overrides,
  }
}

function renderPage() {
  return render(<MemoryRouter><IndexPage /></MemoryRouter>)
}

describe('IndexPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    window.matchMedia = vi.fn().mockReturnValue({
      matches: true,
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
    })
  })

  it('renders real totals from the statistics endpoint', async () => {
    stats.mockResolvedValue(dashboard())
    renderPage()

    await waitFor(() => expect(stats).toHaveBeenCalledWith('token'))
    expect(await screen.findByText('Agent 总数')).toBeInTheDocument()
    // CountUp 有 1100ms 动画，放宽等待时间等它跑到终值
    await waitFor(() => expect(screen.getByText('1,234')).toBeInTheDocument(), { timeout: 3000 })
    expect(screen.getByText('客服助手')).toBeInTheDocument()
    // 「42 轮对话」由 CountUp 与单位文本两个节点组成，用容器文本断言
    await waitFor(() => {
      expect(document.querySelector('.dashboard-agent__foot')?.textContent).toContain('42 轮对话')
    }, { timeout: 3000 })
  })

  it('shows a placeholder instead of zero while loading', () => {
    stats.mockReturnValue(new Promise(() => {}))
    renderPage()

    expect(screen.getAllByText('—').length).toBeGreaterThan(0)
  })

  it('shows an alert and refetches on retry', async () => {
    stats.mockRejectedValueOnce(new Error('统计加载失败'))
    renderPage()

    expect(await screen.findByRole('alert')).toHaveTextContent('统计加载失败')

    stats.mockResolvedValueOnce(dashboard({ agent_total: 3, agent_running: 0, turn_total: 0, recent_agents: [] }))
    await userEvent.setup().click(screen.getByRole('button', { name: '重试' }))

    await waitFor(() => expect(stats).toHaveBeenCalledTimes(2))
    await waitFor(() => expect(screen.queryByRole('alert')).not.toBeInTheDocument())
  })

  it('renders an empty-state prompt when there are no agents', async () => {
    stats.mockResolvedValue(dashboard({ agent_total: 0, agent_running: 0, agent_enabled: 0, enabled_percent: 0, turn_total: 0, recent_agents: [] }))
    renderPage()

    expect(await screen.findByText('还没有 Agent，创建一个开始使用。')).toBeInTheDocument()
  })
})
