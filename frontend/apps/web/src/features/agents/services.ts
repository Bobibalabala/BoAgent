import { api } from '@/shared/utils/api'

import type { ToolCatalogItem } from '@/features/tools/types'
import type { ToolListParams } from '@/features/tools/types'
import { toolService } from '@/features/tools/services'
import { mcpService } from '@/features/mcps/services'
import { skillService } from '@/features/skills/services'
import type { Agent, AgentListParams, AgentListResponse, AgentMutationValues, AgentPublishRequest, AgentPublishResponse, AgentVersion, DashboardStats, ModelListResponse, ResourceKind, ResourceOption, ToolResourcePage } from './types'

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

  stats(token: string) {
    return api.get<DashboardStats>('/agents/stats', token)
  },

  listModels(token: string) {
    return api.get<ModelListResponse>('/models/', token)
  },

  get(agentId: string, token: string) {
    return api.get<Agent>(`/agents/${encodeURIComponent(agentId)}`, token)
  },

  create(values: AgentMutationValues, token: string) {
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
  async list(kind: ResourceKind, token: string): Promise<ResourceOption[]> {
    if (kind === 'mcp') {
      const result = await mcpService.list(token)
      return result.items.map((mcp) => ({ id: mcp.mcp_id, name: mcp.name, description: `${mcp.tool_namespace} · ${mcp.description ?? ''}`, available: mcp.enabled }))
    }
    if (kind === 'skill') {
      const result = await skillService.list(token)
      return result.items.map((skill) => ({
        id: skill.skill_id,
        name: skill.name,
        description: `${skill.is_public ? '公开' : '私有'} · ${skill.description}`,
        available: true,
      }))
    }
    if (kind !== 'tool') return []
    const result = await this.searchTools({}, token)
    return result.items
  },

  async searchTools(params: ToolListParams, token: string): Promise<ToolResourcePage> {
    const result = await toolService.list(token, params)
    const implementationAvailableById = new Map(
      result.items.map((tool) => [tool.tool_id, tool.implementation_available]),
    )
    return {
      items: result.items.map((tool: ToolCatalogItem) => ({
        id: tool.tool_id,
        name: tool.name,
        description: `${tool.tool_type === 'builtin' ? '内置' : 'HTTP'} · ${tool.description}`,
        available: tool.implementation_available,
      })),
      total: result.total,
      implementationAvailableById,
    }
  },
}
