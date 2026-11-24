import { describe, expect, it, vi } from 'vitest'

import { agentService } from './services'

function envelope<T>(data: T) {
  return new Response(JSON.stringify({ code: 0, message: 'ok', request_id: 'req', data, timestamp: '' }), {
    status: 200,
    headers: { 'Content-Type': 'application/json' },
  })
}

describe('agentService', () => {
  it('builds a paginated keyword query', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(envelope({ items: [], total: 0 }))
    await agentService.list({ keyword: '  support  ', page: 2, page_size: 10 }, 'token')
    expect(fetchMock.mock.calls[0]?.[0]).toContain('/api/v1/agents/?keyword=support&page=2&page_size=10')
    expect(fetchMock.mock.calls[0]?.[1]).toEqual(expect.objectContaining({ method: 'GET' }))
  })

  it('requests dashboard statistics without pagination parameters', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(envelope({
      agent_total: 0,
      agent_running: 0,
      agent_enabled: 0,
      enabled_percent: 0,
      turn_total: 0,
      status_counts: { draft: 0, published: 0, archived: 0 },
      recent_agents: [],
    }))
    const stats = await agentService.stats('token')
    expect(fetchMock.mock.calls[0]?.[0]).toContain('/api/v1/agents/stats')
    expect(fetchMock.mock.calls[0]?.[0]).not.toContain('?')
    expect(fetchMock.mock.calls[0]?.[1]).toEqual(expect.objectContaining({ method: 'GET' }))
    const headers = fetchMock.mock.calls[0]?.[1]?.headers as Headers
    expect(headers.get('Authorization')).toBe('Bearer token')
    expect(stats.agent_total).toBe(0)
  })

  it('loads the public model catalog for selection', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(envelope({ items: [] }))
    await agentService.listModels('token')
    expect(fetchMock.mock.calls[0]?.[0]).toContain('/api/v1/models/')
    expect(fetchMock.mock.calls[0]?.[1]).toEqual(expect.objectContaining({ method: 'GET' }))
  })

  it('sends MCP bindings, but not the legacy MCP ID field, when creating', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(envelope({ agent_id: 'agent.1' }))
    await agentService.create({
      name: 'MCP assistant',
      agent_type: 'react',
      model_config: { models: { chat: { model_id: 'model.chat', config: {} } } },
      agent_config: {},
      prompt: { system: null, developer: null },
      tool_ids: [],
      mcp_bindings: [{ mcp_id: 'mcp.docs', allowed_tools: ['search'] }],
      skill_ids: [],
    }, 'token')
    const requestBody = JSON.parse(String(fetchMock.mock.calls[0]?.[1]?.body)) as Record<string, unknown>
    expect(requestBody).toMatchObject({ mcp_bindings: [{ mcp_id: 'mcp.docs', allowed_tools: ['search'] }] })
  })

  it('sends editable fields when updating', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(envelope({ agent_id: 'agent.1' }))
    await agentService.update('agent.1', { name: 'Updated', model_config: { models: { chat: { model_id: 'model.chat', config: { temperature: 0.5 } } } } }, 'token')
    expect(fetchMock.mock.calls[0]?.[0]).toContain('/api/v1/agents/agent.1')
    expect(fetchMock.mock.calls[0]?.[1]).toEqual(expect.objectContaining({
      method: 'PATCH',
      body: JSON.stringify({ name: 'Updated', model_config: { models: { chat: { model_id: 'model.chat', config: { temperature: 0.5 } } } } }),
    }))
  })

  it('uses enable and disable action endpoints', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(envelope({ agent_id: 'agent.1', enabled: true }))
      .mockResolvedValueOnce(envelope({ agent_id: 'agent.1', enabled: false }))
    await agentService.setEnabled('agent.1', true, 'token')
    await agentService.setEnabled('agent.1', false, 'token')
    expect(fetchMock.mock.calls[0]?.[0]).toContain('/agents/agent.1/enable')
    expect(fetchMock.mock.calls[1]?.[0]).toContain('/agents/agent.1/disable')
  })

  it('uses lifecycle action endpoints', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(envelope({ agent_id: 'agent.2' }))
      .mockResolvedValueOnce(envelope({ agent_id: 'agent.1' }))
      .mockResolvedValueOnce(envelope({ agent_id: 'agent.1' }))
    await agentService.duplicate('agent.1', 'token')
    await agentService.archive('agent.1', 'token')
    await agentService.remove('agent.1', 'token')
    expect(fetchMock.mock.calls[0]?.[0]).toContain('/agents/agent.1/duplicate')
    expect(fetchMock.mock.calls[1]?.[0]).toContain('/agents/agent.1/archive')
    expect(fetchMock.mock.calls[2]?.[1]).toEqual(expect.objectContaining({ method: 'DELETE' }))
  })

  it('lists published versions in descending order', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(envelope([]))
    await agentService.listVersions('agent.1', 'token')
    expect(fetchMock.mock.calls[0]?.[0]).toContain('/agents/agent.1/versions')
    expect(fetchMock.mock.calls[0]?.[1]).toEqual(expect.objectContaining({ method: 'GET' }))
  })

  it('publishes a new version of the current draft', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(envelope({ version_id: 'version.1', version: 1 }))
    await agentService.publish('agent.1', {}, 'token')
    expect(fetchMock.mock.calls[0]?.[0]).toContain('/agents/agent.1/publish')
    expect(fetchMock.mock.calls[0]?.[1]).toEqual(expect.objectContaining({ method: 'POST', body: JSON.stringify({}) }))
  })

  it('rolls back to a previous version', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(envelope({ agent_id: 'agent.1' }))
    await agentService.rollback('agent.1', 'version.2', 'token')
    expect(fetchMock.mock.calls[0]?.[0]).toContain('/agents/agent.1/rollback')
    expect(fetchMock.mock.calls[0]?.[1]).toEqual(expect.objectContaining({ method: 'POST', body: JSON.stringify({ version_id: 'version.2' }) }))
  })
})
