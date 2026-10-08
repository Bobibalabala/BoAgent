import { api } from '@/shared/utils/api'

import type { Agent, AgentListParams, AgentListResponse, AgentMutationValues, AgentPublishRequest, AgentPublishResponse, AgentValues, AgentVersion, ModelListResponse } from './types'

function toQuery(params: AgentListParams) {
  const query = new URLSearchParams()
  if (params.keyword?.trim()) query.set('keyword', params.keyword.trim())
  if (params.page) query.set('page', String(params.page))
  if (params.page_size) query.set('page_size', String(params.page_size))
  const value = query.toString()
  return value ? `?${value}` : ''
}

export const agentService = {
  list(params: AgentListParams, token: string) {
    return api.get<AgentListResponse>(`/agents/${toQuery(params)}`, token)
  },

  listModels(token: string) {
    return api.get<ModelListResponse>('/models/', token)
  },

  get(agentId: string, token: string) {
    return api.get<Agent>(`/agents/${encodeURIComponent(agentId)}`, token)
  },

  create(values: AgentValues, token: string) {
    return api.post<Agent>('/agents/', values, token)
  },

  update(agentId: string, values: AgentMutationValues, token: string) {
    return api.patch<Agent>(`/agents/${encodeURIComponent(agentId)}`, values, token)
  },

  duplicate(agentId: string, token: string) {
    return api.post<Agent>(`/agents/${encodeURIComponent(agentId)}/duplicate`, undefined, token)
  },

  archive(agentId: string, token: string) {
    return api.post<Agent>(`/agents/${encodeURIComponent(agentId)}/archive`, undefined, token)
  },

  setEnabled(agentId: string, enabled: boolean, token: string) {
    return api.post<Agent>(`/agents/${encodeURIComponent(agentId)}/${enabled ? 'enable' : 'disable'}`, undefined, token)
  },

  remove(agentId: string, token: string) {
    return api.delete<Agent>(`/agents/${encodeURIComponent(agentId)}`, token)
  },

  listVersions(agentId: string, token: string) {
    return api.get<AgentVersion[]>(`/agents/${encodeURIComponent(agentId)}/versions`, token)
  },

  publish(agentId: string, values: AgentPublishRequest, token: string) {
    return api.post<AgentPublishResponse>(`/agents/${encodeURIComponent(agentId)}/publish`, values, token)
  },

  rollback(agentId: string, versionId: string, token: string) {
    return api.post<Agent>(`/agents/${encodeURIComponent(agentId)}/rollback`, { version_id: versionId }, token)
  },
}

export const agentResourceService = {
  async list(_kind: 'tool' | 'mcp' | 'skill', _token: string) {
    // Resource catalog endpoints are not available yet; keep the selector boundary replaceable.
    return []
  },
}
