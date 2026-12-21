import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { useAuthStore } from '@/shared/stores/auth'

import { SessionsPage } from './SessionsPage'
import { sessionService } from './services'
import type { SessionDetail, SessionPage } from './types'

vi.mock('./services', () => ({ sessionService: { list: vi.fn(), get: vi.fn(), listAgentOptions: vi.fn() } }))
vi.mock('@/features/agents/services', () => ({ agentService: { list: vi.fn() } }))
vi.mock('@/features/agents/useWorkspaceFiles', () => ({
  useWorkspaceFiles: () => ({ files: [], isLoading: false, error: null, selectedPath: null, previewUrl: null, previewText: null, refresh: vi.fn(), select: vi.fn(), download: vi.fn(), closePreview: vi.fn() }),
}))
vi.mock('@/features/agents/components/WorkspaceBrowser', () => ({ WorkspaceBrowser: () => <div aria-label="工作区文件" /> }))

const session = {
  session_id: 'session.1',
  agent_id: 'agent.1',
  agent_name: '助手 A',
  title: '首轮问题',
  turn_count: 51,
  created_at: 1000,
  updated_at: 2000,
  last_turn_at: 2000,
}

function detail(turns: SessionDetail['turns'], turnTotal: number): SessionDetail {
  return { ...session, turns, turn_total: turnTotal }
}

function turn(index: number): SessionDetail['turns'][number] {
  return {
    turn_id: `turn.${index}`,
    agent_id: 'agent.1',
    agent_version_id: 'version.1',
    turn_index: index,
    status: 'completed',
    query: { blocks: [{ type: 'text', text: `问题 ${index}` }] },
    answer: { blocks: [{ type: 'text', text: `回答 ${index}` }], tool_calls: [] },
    usage: null,
    error_code: null,
    error_message: null,
    started_at: index,
    completed_at: index + 1,
  }
}

function renderPage() {
  return render(<MemoryRouter><SessionsPage /></MemoryRouter>)
}

describe('SessionsPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    useAuthStore.setState({ accessToken: 'token' })
    vi.mocked(sessionService.listAgentOptions).mockResolvedValue([{ agent_id: 'agent.1', name: '助手 A' }])
    vi.mocked(sessionService.list).mockResolvedValue({ items: [session], total: 1 } satisfies SessionPage)
  })

  it('loads the default list and shows the read-only detail after selection', async () => {
    renderPage()
    expect(await screen.findByRole('heading', { name: '会话管理' })).toBeInTheDocument()
    await waitFor(() => expect(sessionService.list).toHaveBeenCalledWith({ page: 1, page_size: 20 }, 'token'))
    expect(screen.queryByRole('button', { name: /删除|发送|继续/ })).not.toBeInTheDocument()

    vi.mocked(sessionService.get).mockResolvedValue(detail([turn(1)], 1))
    fireEvent.click(screen.getByRole('row', { name: /首轮问题 session\.1 51 助手 A/ }))

    expect(await screen.findByText('回答 1')).toBeInTheDocument()
    expect(screen.getByText('Turn ID: turn.1')).toBeInTheDocument()
    const detailPanel = screen.getByLabelText('会话详情')
    expect(within(detailPanel).getByText('问题 1').closest('.justify-end')).toBeInTheDocument()
    expect(within(detailPanel).getByText('回答 1').closest('.flex.items-start')).toBeInTheDocument()
    expect(screen.queryByRole('textbox')).not.toBeInTheDocument()
  })

  it('shows only the session list until a session is selected, then returns to the list', async () => {
    renderPage()
    expect(await screen.findByRole('heading', { name: '会话管理' })).toBeInTheDocument()
    expect(screen.queryByLabelText('会话详情')).not.toBeInTheDocument()
    expect(screen.getByLabelText('会话列表')).toBeInTheDocument()
    expect(screen.getByRole('columnheader', { name: 'Title' })).toBeInTheDocument()
    expect(screen.getByRole('columnheader', { name: 'Session ID' })).toBeInTheDocument()
    expect(screen.getByRole('columnheader', { name: '轮数' })).toBeInTheDocument()
    expect(screen.getByRole('columnheader', { name: 'Agent' })).toBeInTheDocument()
    expect(screen.getByRole('columnheader', { name: '时间' })).toBeInTheDocument()
    expect(screen.getByRole('cell', { name: '首轮问题' })).toBeInTheDocument()
    expect(screen.getByRole('cell', { name: 'session.1' })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: '会话管理' }).closest('section')).toHaveClass('h-full', 'overflow-hidden')
    expect(screen.getByLabelText('会话列表')).toHaveClass('flex-1', 'min-h-0')
    expect(screen.getByRole('heading', { name: '最近会话' }).parentElement).toHaveClass('shrink-0')
    expect(screen.getByRole('table').parentElement).toHaveClass('overflow-y-auto')
    await waitFor(() => expect(sessionService.list).toHaveBeenCalledWith({ page: 1, page_size: 20 }, 'token'))

    vi.mocked(sessionService.get).mockResolvedValue(detail([turn(1)], 1))
    fireEvent.click(screen.getByRole('row', { name: /首轮问题 session\.1 51 助手 A/ }))
    expect(await screen.findByLabelText('会话详情')).toBeInTheDocument()
    expect(screen.queryByLabelText('会话列表')).not.toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: '返回会话列表' }))
    expect(screen.getByLabelText('会话列表')).toBeInTheDocument()
    expect(screen.queryByLabelText('会话详情')).not.toBeInTheDocument()
  })

  it('shows the published Session workspace from its detail view', async () => {
    vi.mocked(sessionService.get).mockResolvedValue(detail([turn(1)], 1))
    renderPage()
    fireEvent.click(await screen.findByRole('row', { name: /首轮问题 session\.1 51 助手 A/ }))
    await screen.findByText('回答 1')

    fireEvent.click(screen.getByRole('button', { name: '工作区' }))

    const workspaceButton = screen.getByRole('button', { name: '工作区' })
    expect(workspaceButton.parentElement).not.toHaveClass('border')
    expect(workspaceButton.parentElement).toHaveAttribute('role', 'group')
    expect(workspaceButton).toHaveClass('border-transparent')
    expect(screen.getByLabelText('工作区文件')).toBeInTheDocument()
  })

  it('renders uploaded image attachments from published history', async () => {
    vi.mocked(sessionService.get).mockResolvedValue(detail([{
      ...turn(1),
      attachments: [{ file_id: 'file.1', filename: 'photo.png', mime_type: 'image/png', size: 10 }],
      query: { blocks: [{ type: 'image', file_id: 'file.1' }] },
    }], 1))
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(new Blob(['image']), { status: 200 }))
    Object.defineProperty(URL, 'createObjectURL', { configurable: true, value: vi.fn(() => 'blob:uploaded-history') })
    renderPage()
    fireEvent.click(await screen.findByRole('row', { name: /首轮问题 session\.1 51 助手 A/ }))

    expect(await screen.findByRole('img', { name: 'photo.png' })).toHaveAttribute('src', 'blob:uploaded-history')
    expect(fetchMock).toHaveBeenCalledWith(expect.stringContaining('/attachments/file.1/content'), expect.any(Object))
  })


  it('renders generated image assets from the Turn answer', async () => {
    vi.mocked(sessionService.get).mockResolvedValue(detail([
      {
        ...turn(1),
        assets: [{ asset_id: 'asset.1', type: 'image', source: 'image_generation', filename: 'generated.png', mime_type: 'image/png', size: 10 }],
        answer: { blocks: [{ type: 'image', asset_id: 'asset.1', filename: 'generated.png', mime_type: 'image/png' }], tool_calls: [] },
      },
    ], 1))
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(new Blob(['image']), { status: 200 }))
    Object.defineProperty(URL, 'createObjectURL', { configurable: true, value: vi.fn(() => 'blob:generated') })
    renderPage()
    fireEvent.click(await screen.findByRole('row', { name: /首轮问题 session\.1 51 助手 A/ }))
    expect(await screen.findByRole('img', { name: 'generated.png' })).toHaveAttribute('src', 'blob:generated')
    expect(screen.getByRole('button', { name: '下载图片 generated.png' })).toBeInTheDocument()
    expect(fetchMock).toHaveBeenCalledWith(expect.stringContaining('/assets/asset.1/content'), expect.any(Object))
  })

  it('renders generated images from legacy tool-call results', async () => {
    vi.mocked(sessionService.get).mockResolvedValue(detail([
      {
        ...turn(1),
        assets: [{ asset_id: 'asset.legacy', type: 'image', source: 'image_generation', filename: 'legacy.png', mime_type: 'image/png', size: 10 }],
        answer: {
          blocks: [{ type: 'text', text: '已生成' }],
          tool_calls: [{ call_id: 'call.legacy', name: 'image_generation', status: 'completed', result: JSON.stringify({ type: 'image', asset_id: 'asset.legacy', filename: 'legacy.png', mime_type: 'image/png' }) }],
        },
      },
    ], 1))
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(new Blob(['image']), { status: 200 }))
    Object.defineProperty(URL, 'createObjectURL', { configurable: true, value: vi.fn(() => 'blob:legacy') })
    renderPage()
    fireEvent.click(await screen.findByRole('row', { name: /首轮问题 session\.1 51 助手 A/ }))
    expect(await screen.findByRole('img', { name: 'legacy.png' })).toHaveAttribute('src', 'blob:legacy')
  })


  it('loads all turn pages for a long session', async () => {
    vi.mocked(sessionService.get)
      .mockResolvedValueOnce(detail(Array.from({ length: 50 }, (_, index) => turn(index + 1)), 51))
      .mockResolvedValueOnce(detail([turn(51)], 51))
    renderPage()
    fireEvent.click(await screen.findByRole('row', { name: /首轮问题 session\.1 51 助手 A/ }))

    expect(await screen.findByText('回答 51')).toBeInTheDocument()
    expect(sessionService.get).toHaveBeenNthCalledWith(1, 'session.1', { page: 1, page_size: 50 }, 'token')
    expect(sessionService.get).toHaveBeenNthCalledWith(2, 'session.1', { page: 2, page_size: 50 }, 'token')
  })

  it('applies the Agent filter immediately when the selection changes', async () => {
    renderPage()
    const agentFilter = await screen.findByLabelText('按 Agent 筛选')
    fireEvent.change(agentFilter, { target: { value: 'agent.1' } })

    await waitFor(() => expect(sessionService.list).toHaveBeenLastCalledWith({
      agent_id: 'agent.1',
      page: 1,
      page_size: 20,
    }, 'token'))
  })

  it('validates date range and applies Agent plus local-day timestamps', async () => {
    renderPage()
    await screen.findByText('助手 A')
    fireEvent.change(screen.getByLabelText('开始日期'), { target: { value: '2026-11-12' } })
    fireEvent.change(screen.getByLabelText('结束日期'), { target: { value: '2026-11-11' } })
    fireEvent.click(screen.getByRole('button', { name: '筛选' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('开始日期不能晚于结束日期')

    fireEvent.change(screen.getByLabelText('按 Agent 筛选'), { target: { value: 'agent.1' } })
    await waitFor(() => expect(sessionService.list).toHaveBeenLastCalledWith({
      agent_id: 'agent.1',
      page: 1,
      page_size: 20,
    }, 'token'))
    fireEvent.change(screen.getByLabelText('结束日期'), { target: { value: '2026-11-12' } })
    fireEvent.click(screen.getByRole('button', { name: '筛选' }))
    await waitFor(() => expect(sessionService.list).toHaveBeenLastCalledWith({
      agent_id: 'agent.1',
      created_from: new Date(2026, 10, 12).getTime(),
      created_to: new Date(2026, 10, 13).getTime() - 1,
      page: 1,
      page_size: 20,
    }, 'token'))
  })
})
