import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { AgentMcpPicker } from './AgentMcpPicker'

const { list, discover } = vi.hoisted(() => ({ list: vi.fn(), discover: vi.fn() }))

vi.mock('@/features/mcps/services', () => ({
  mcpService: { list, discover },
}))

const mcps = [
  { mcp_id: 'mcp-files', name: 'Filesystem', description: '文件工具', tool_namespace: 'files', transport: 'stdio', enabled: true, credential_configured: false },
  { mcp_id: 'mcp-github', name: 'GitHub', description: '代码仓库工具', tool_namespace: 'github', transport: 'streamable_http', enabled: true, credential_configured: true },
]
const tools = [
  { name: 'read_file', description: '读取文件', input_schema: {} },
  { name: 'write_file', description: '写入文件', input_schema: {} },
]

function renderPicker(bindings: Array<{ mcp_id: string; allowed_tools: string[] }> = [], onChange = vi.fn()) {
  return render(<AgentMcpPicker bindings={bindings} token="token" onChange={onChange} />)
}

describe('AgentMcpPicker', () => {
  beforeEach(() => {
    list.mockReset().mockResolvedValue({ items: mcps, total: mcps.length })
    discover.mockReset().mockResolvedValue({ mcp_id: 'mcp-files', tools })
  })

  it('filters MCP candidates by name, namespace and description', async () => {
    const user = userEvent.setup()
    renderPicker()
    expect(await screen.findByText('Filesystem')).toBeInTheDocument()
    await user.type(screen.getByRole('textbox', { name: '搜索 MCP 名称、namespace 或描述' }), 'github')
    expect(screen.getByText('GitHub')).toBeInTheDocument()
    expect(screen.queryByText('Filesystem')).not.toBeInTheDocument()
  })

  it('binds an MCP with wildcard and opens the tool dialog', async () => {
    const user = userEvent.setup()
    const onChange = vi.fn()
    renderPicker([], onChange)
    await user.click(await screen.findByRole('button', { name: '配置 Filesystem 的工具' }))
    expect(onChange).toHaveBeenCalledWith([{ mcp_id: 'mcp-files', allowed_tools: ['*'] }])
    expect(await screen.findByRole('dialog')).toBeInTheDocument()
    expect(discover).toHaveBeenCalledWith('mcp-files', 'token')
  })

  it('searches tools without changing the binding', async () => {
    const user = userEvent.setup()
    const onChange = vi.fn()
    renderPicker([{ mcp_id: 'mcp-files', allowed_tools: ['*'] }], onChange)
    await user.click(await screen.findByRole('button', { name: '配置 Filesystem 的工具' }))
    expect(await screen.findByText('read_file')).toBeInTheDocument()
    await user.type(screen.getByRole('textbox', { name: '搜索 MCP 工具' }), 'write')
    expect(screen.getByText('write_file')).toBeInTheDocument()
    expect(screen.queryByText('read_file')).not.toBeInTheDocument()
    expect(onChange).not.toHaveBeenCalled()
  })

  it('expands wildcard when one tool is unchecked and supports empty selection', async () => {
    const user = userEvent.setup()
    const onChange = vi.fn()
    renderPicker([{ mcp_id: 'mcp-files', allowed_tools: ['*'] }], onChange)
    await user.click(await screen.findByRole('button', { name: '配置 Filesystem 的工具' }))
    await user.click(await screen.findByRole('checkbox', { name: /read_file/ }))
    expect(onChange).toHaveBeenLastCalledWith([{ mcp_id: 'mcp-files', allowed_tools: ['write_file'] }])
    expect(screen.getByRole('button', { name: '取消全选' })).toBeInTheDocument()
  })

  it('keeps the binding after closing and uses cached discovery on reopen', async () => {
    const user = userEvent.setup()
    const bindings = [{ mcp_id: 'mcp-files', allowed_tools: ['*'] }]
    renderPicker(bindings)
    await user.click(await screen.findByRole('button', { name: '配置 Filesystem 的工具' }))
    await screen.findByText('read_file')
    await user.click(screen.getByRole('button', { name: '完成' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    await user.click(screen.getByRole('button', { name: '配置 Filesystem 的工具' }))
    expect(discover).toHaveBeenCalledTimes(1)
    expect(await screen.findByText('read_file')).toBeInTheDocument()
  })
})
