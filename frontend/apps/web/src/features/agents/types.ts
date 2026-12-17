import type { ToolListParams } from '@/features/tools/types'
import type { McpBinding } from '@/features/mcps/types'

export type AgentStatus = 'draft' | 'published' | 'archived'
export type AgentType = 'react' | 'planning'

export interface AgentPrompt {
  system: string | null
  developer: string | null
}

export interface AgentImageGenerationConfig {
  model_id?: string
  config?: { size?: string; quality?: string }
}

export interface AgentImageEditingConfig {
  model_id?: string
  config?: { size?: string; quality?: string }
}
export interface AgentChatRoleConfig {
  model_id: string
  config: AgentModelConfig
}

export interface AgentModelRoles {
  chat: AgentChatRoleConfig
  image_generation?: AgentImageGenerationConfig
  image_editing?: AgentImageEditingConfig
}

export interface AgentModelConfig {
  temperature?: number
  top_p?: number
  max_tokens?: number
  timeout?: number
  retry_policy?: { max_retries?: number }
  thinking?: { enabled?: boolean; effort?: 'low' | 'medium' | 'high' }
  models?: AgentModelRoles
}

export interface AgentConfig {
  max_iterations?: number
  context?: { history_turns?: number }
  [key: string]: unknown
}

export interface ModelOption {
  model_id: string
  provider: string
  model_kind: string
  model_name: string
  model_alias: string | null
  description: string | null
  enabled: boolean
  confirmed_capabilities?: {
    operations: Array<{
      name: string
      input_modalities: string[]
      output_modalities: string[]
    }>
  }
}

export interface ModelListResponse {
  items: ModelOption[]
}

export interface Agent {
  agent_id: string
  owner_id: string
  name: string
  description: string | null
  status: AgentStatus
  enabled: boolean
  agent_type: AgentType
  model_config: AgentModelConfig
  agent_config: AgentConfig
  prompt: AgentPrompt
  tool_ids: string[]
  mcp_bindings?: McpBinding[]
  skill_ids: string[]
  created_at: number
  updated_at: number
  published_version?: string | null
  published_name?: string | null
  published_version_number?: number | null
}

export interface AgentVersion {
  version_id: string
  agent_id: string
  version: number
  published_by: string
  published_at: number
  release_note: string | null
  snapshot: Record<string, unknown>
}

export interface AgentVersionListResponse {
  items: AgentVersion[]
  total: number
}

export interface AgentPublishRequest {
  release_note?: string | null
}

export type AgentPublishResponse = AgentVersion

export interface AgentListParams {
  keyword?: string
  page?: number
  page_size?: number
}

export interface AgentListResponse {
  items: Agent[]
  total: number
}

/** 总览页「最近 Agent」条目，字段与 `/agents/stats` 响应一致。 */
export interface RecentAgentStat {
  agent_id: string
  name: string
  description: string | null
  status: string
  enabled: boolean
  published_version: string | null
  updated_at: number
  turn_count: number
}

/** 总览页聚合统计，全部为当前用户可见范围内的全量值。 */
export interface DashboardStats {
  agent_total: number
  agent_running: number
  agent_enabled: number
  enabled_percent: number
  turn_total: number
  status_counts: Record<string, number>
  recent_agents: RecentAgentStat[]
}

export interface AgentValues {
  name: string
  description: string
  agent_type: AgentType
  model_config: AgentModelConfig
  agent_config: AgentConfig
  prompt: AgentPrompt
  tool_ids: string[]
  mcp_bindings: McpBinding[]
  skill_ids: string[]
}

export type AgentMutationValues = {
  name?: string
  description?: string | null
  agent_type?: AgentType
  model_config?: AgentModelConfig
  agent_config?: AgentConfig
  prompt?: AgentPrompt | null
  tool_ids?: string[]
  mcp_bindings?: McpBinding[]
  skill_ids?: string[]
}

export type ResourceKind = 'tool' | 'mcp' | 'skill'

export interface ResourceOption {
  id: string
  name: string
  description?: string | null
  available?: boolean
}

export interface ToolResourcePage {
  items: ResourceOption[]
  total: number
  implementationAvailableById: Map<string, boolean>
}

export interface ResourceService {
  list(kind: ResourceKind, token: string): Promise<ResourceOption[]>
  searchTools(params: ToolListParams, token: string): Promise<ToolResourcePage>
}
