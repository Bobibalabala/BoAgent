import { describe, expect, it, vi } from 'vitest'

import { mcpService } from './services'

function envelope<T>(data: T) {
  return new Response(JSON.stringify({ code: 0, message: 'ok', request_id: 'req', data, timestamp: '' }), { status: 200 })
}

describe('mcpService', () => {
  it('uses MCP CRUD and discovery endpoints', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(envelope({ items: [], total: 0 }))
      .mockResolvedValueOnce(envelope({ mcp_id: 'mcp.1' }))
      .mockResolvedValueOnce(envelope({ mcp_id: 'mcp.1', tools: [{ name: 'raw_tool', description: '', input_schema: {} }] }))
    await mcpService.list('token', { keyword: ' docs ', page: 1 })
    await mcpService.setEnabled('mcp.1', true, 'token')
    const result = await mcpService.discover('mcp.1', 'token')
    expect(fetchMock.mock.calls[0]?.[0]).toContain('/mcps/?keyword=docs&page=1')
    expect(fetchMock.mock.calls[1]?.[0]).toContain('/mcps/mcp.1/enable')
    expect(fetchMock.mock.calls[2]?.[0]).toContain('/mcps/mcp.1/discover')
    expect(result.tools[0]?.name).toBe('raw_tool')
  })
})
