import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { ToolCatalogPage } from './tools'

const { fetchTools, setEnabled, test } = vi.hoisted(() => ({ fetchTools: vi.fn(), setEnabled: vi.fn(), test: vi.fn() }))

vi.mock('@/features/tools/services', () => ({
  toolService: {
    create: vi.fn(),
    update: vi.fn(),
    setEnabled,
    test,
  },
}))

vi.mock('@/features/tools/stores', () => ({
  useToolStore: (selector: (state: unknown) => unknown) => selector({
    tools: [{ tool_id: 'tool.time', tool_type: 'builtin', name: 'get_time', description: '获取时间', input_schema: {}, config: {}, enabled: true, implementation_available: true, version: 1 }],
    filters: { keyword: '', type: 'all', enabled: 'all' },
    isLoading: false,
    error: null,
    fetchTools,
    setFilters: vi.fn(),
  }),
  filterTools: (tools: unknown[]) => tools,
}))

vi.mock('@/shared/stores/auth', () => ({ useAuthStore: (selector: (state: unknown) => unknown) => selector({ accessToken: 'token' }) }))

describe('ToolCatalogPage', () => {
  beforeEach(() => { vi.clearAllMocks(); fetchTools.mockResolvedValue(undefined); setEnabled.mockResolvedValue({}); test.mockResolvedValue({ tool_id: 'tool.time', success: true, duration_ms: 1, response: 'ok', status_code: null, truncated: false, error: null }) })

  it('does not show management controls for regular users', () => {
    render(<ToolCatalogPage />)
    expect(screen.getByRole('heading', { name: '工具目录' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: '添加 HTTP 工具' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: '测试 get_time' })).not.toBeInTheDocument()
  })

  it('allows administrators to open the test panel', async () => {
    render(<ToolCatalogPage admin />)
    fireEvent.click(screen.getByRole('button', { name: '查看 get_time' }))
    fireEvent.click(screen.getByRole('button', { name: '运行测试' }))
    await waitFor(() => expect(test).toHaveBeenCalledWith('tool.time', { arguments: {} }, 'token'))
  })
})
