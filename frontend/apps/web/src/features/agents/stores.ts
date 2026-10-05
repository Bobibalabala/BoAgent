import { create } from 'zustand'

import { agentService } from './services'
import type { Agent, AgentListParams, AgentMutationValues, AgentValues } from './types'

interface AgentState {
  agents: Agent[]
  total: number
  isLoading: boolean
  error: string | null
  params: Required<Pick<AgentListParams, 'page' | 'page_size'>> & Pick<AgentListParams, 'keyword'>
  setKeyword: (keyword: string) => void
  setPage: (page: number) => void
  fetchAgents: (token: string) => Promise<void>
  removeAgent: (agentId: string) => void
  clearError: () => void
}

function toError(error: unknown) {
  return error instanceof Error ? error.message : 'Agent 请求失败，请稍后重试'
}

export const useAgentStore = create<AgentState>((set, get) => ({
  agents: [],
  total: 0,
  isLoading: false,
  error: null,
  params: { keyword: undefined, page: 1, page_size: 20 },

  setKeyword: (keyword) => set({ params: { ...get().params, keyword: keyword || undefined, page: 1 } }),
  setPage: (page) => set({ params: { ...get().params, page } }),

  fetchAgents: async (token) => {
    set({ isLoading: true, error: null })
    try {
      const data = await agentService.list(get().params, token)
      set({ agents: data.items, total: data.total, isLoading: false })
    } catch (error) {
      set({ error: toError(error), isLoading: false })
    }
  },

  removeAgent: (agentId) => set((state) => ({
    agents: state.agents.filter((agent) => agent.agent_id !== agentId),
    total: Math.max(0, state.total - 1),
  })),

  clearError: () => set({ error: null }),
}))

export interface AgentEditorState {
  values: AgentValues
  savedValues: AgentValues
  agent: Agent | null
  isLoading: boolean
  isSaving: boolean
  error: string | null
}

export function agentToValues(agent?: Agent | null): AgentValues {
  return {
    name: agent?.name ?? '',
    description: agent?.description ?? '',
    agent_type: agent?.agent_type ?? 'react',
    model_id: agent?.model_id ?? '',
    model_config: agent?.model_config ?? {},
    agent_config: agent?.agent_config ?? {},
    system_prompt: agent?.system_prompt ?? '',
    tool_ids: agent?.tool_ids ?? [],
    mcp_ids: agent?.mcp_ids ?? [],
    skill_ids: agent?.skill_ids ?? [],
  }
}

export function isAgentDirty(values: AgentValues, savedValues: AgentValues) {
  return JSON.stringify(values) !== JSON.stringify(savedValues)
}

export function toAgentMutation(values: AgentValues): AgentMutationValues {
  return {
    name: values.name.trim(),
    description: values.description.trim() || null,
    agent_type: values.agent_type,
    model_id: values.model_id.trim() || null,
    model_config: values.model_config,
    agent_config: values.agent_config,
    system_prompt: values.system_prompt || null,
    tool_ids: values.tool_ids,
    mcp_ids: values.mcp_ids,
    skill_ids: values.skill_ids,
  }
}
