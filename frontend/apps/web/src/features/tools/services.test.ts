import { describe, expect, it, vi } from 'vitest'

import { toolService } from './services'

function envelope<T>(data: T) {
  return new Response(JSON.stringify({ code: 0, message: 'ok', request_id: 'req', data, timestamp: '' }), { status: 200, headers: { 'Content-Type': 'application/json' } })
}

describe('toolService', () => {
  it('loads the regular usable catalog', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(envelope({ items: [], total: 0 }))
    await toolService.list('token')
    expect(fetchMock.mock.calls[0]?.[0]).toContain('/api/v1/tools/')
    expect(fetchMock.mock.calls[0]?.[1]).toEqual(expect.objectContaining({ method: 'GET' }))
  })

  it('passes remote search keyword and pagination parameters', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(envelope({ items: [], total: 0 }))
    await toolService.list('token', { keyword: '  weather search  ', page: 2, page_size: 50 })
    expect(fetchMock.mock.calls[0]?.[0]).toContain('/api/v1/tools/?keyword=weather+search&page=2&page_size=50')
    expect(fetchMock.mock.calls[0]?.[1]).toEqual(expect.objectContaining({ method: 'GET' }))
  })

  it('uses admin endpoints for mutation and test', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(envelope({ tool_id: 'tool.1' }))
      .mockResolvedValueOnce(envelope({ tool_id: 'tool.1', success: true, status_code: null, duration_ms: 1, response: null, truncated: false, error: null }))
    await toolService.setEnabled('tool.1', false, 'token')
    expect(fetchMock.mock.calls[0]?.[0]).toContain('/tools/admin/tool.1/disable')
    await toolService.test('tool.1', { arguments: { city: 'Shanghai' } }, 'token')
    expect(fetchMock.mock.calls[1]?.[0]).toContain('/tools/admin/tool.1/test')
    expect(fetchMock.mock.calls[1]?.[1]).toEqual(expect.objectContaining({ body: JSON.stringify({ arguments: { city: 'Shanghai' } }) }))
  })
})
