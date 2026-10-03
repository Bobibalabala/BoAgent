import { describe, expect, it, vi } from 'vitest'

import { modelService } from './services'

function envelope<T>(data: T) {
  return new Response(JSON.stringify({ code: 0, message: 'ok', request_id: 'req', data, timestamp: '' }), { status: 200, headers: { 'Content-Type': 'application/json' } })
}

describe('modelService', () => {
  it('builds a fuzzy keyword query', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(envelope({ items: [] }))
    await modelService.list({ keyword: '  vision model  ' }, 'token')
    expect(fetchMock.mock.calls[0]?.[0]).toContain('/api/v1/models/?keyword=vision+model')
    expect(fetchMock.mock.calls[0]?.[1]).toEqual(expect.objectContaining({ method: 'GET' }))
  })

  it('omits an empty api key when updating', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(envelope({ model_id: 'model.1' }))
    await modelService.update('model.1', { model_alias: 'Renamed', api_key: '' }, 'token')
    const init = fetchMock.mock.calls[0]?.[1]
    expect(init?.method).toBe('PATCH')
    expect(init?.body).toBe(JSON.stringify({ model_alias: 'Renamed' }))
  })

  it('duplicates a model without sending the api key', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(envelope({ model_id: 'model.2' }))
    await modelService.duplicate('model.1', { model_name: 'model-b', api_key: '' }, 'token')
    expect(fetchMock.mock.calls[0]?.[0]).toContain('/models/admin/model.1/duplicate')
    expect(fetchMock.mock.calls[0]?.[1]).toEqual(expect.objectContaining({
      method: 'POST',
      body: JSON.stringify({ model_name: 'model-b' }),
    }))
  })

  it('uses a separate action endpoint to change enabled state', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(envelope({ model_id: 'model.1' }))
    await modelService.setEnabled('model.1', true, 'token')
    expect(fetchMock.mock.calls[0]?.[0]).toContain('/models/admin/model.1/enable')
    expect(fetchMock.mock.calls[0]?.[1]).toEqual(expect.objectContaining({ method: 'POST' }))
  })
})
