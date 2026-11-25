import { create } from 'zustand'

import { agentService } from './services'
import type { Agent, AgentListParams, AgentModelConfig, AgentMutationValues, AgentValues } from './types'

export const DEFAULT_SYSTEM_PROMPT = `你是一个可靠、专业的 AI Agent。请遵循以下原则：

- 先准确理解用户目标，再给出清晰、结构化的回答。
- 只陈述有依据的信息；不确定时明确说明，不要编造事实。
- 仅在确有必要时使用工具，并简要说明关键结果。
- 对复杂问题分步骤处理，优先给出可执行的结论。`

const DEFAULT_CHAT_MODEL_CONFIG = {
  temperature: 0.7,
  top_p: 0.9,
  max_tokens: 4096,
  timeout: 30,
  retry_policy: { max_retries: 2 },
}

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
  updateAgentEnabled: (agentId: string, enabled: boolean) => void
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

  updateAgentEnabled: (agentId, enabled) => set((state) => ({
    agents: state.agents.map((agent) => agent.agent_id === agentId ? { ...agent, enabled } : agent),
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
  const isNewAgent = !agent
  const modelConfig = agent?.model_config ?? {}
  const storedModels = modelConfig.models
  const storedChat = storedModels?.chat
  const models = {
    ...storedModels,
    chat: {
      model_id: storedChat?.model_id ?? '',
      config: { ...DEFAULT_CHAT_MODEL_CONFIG, ...(storedChat?.config ?? {}) },
    },
  }
  return {
    name: agent?.name ?? '',
    description: agent?.description ?? '',
    agent_type: agent?.agent_type ?? 'react',
    model_config: { models },
    agent_config: agent?.agent_config ?? {},
    prompt: agent?.prompt ?? { system: isNewAgent ? DEFAULT_SYSTEM_PROMPT : null, developer: null },
    tool_ids: agent?.tool_ids ?? [],
    mcp_bindings: agent?.mcp_bindings ?? [],
    skill_ids: agent?.skill_ids ?? [],
  }
}

export function isAgentDirty(values: AgentValues, savedValues: AgentValues) {
  return JSON.stringify(values) !== JSON.stringify(savedValues)
}

export function updateChatRoleOption<Key extends keyof AgentModelConfig>(
  modelConfig: AgentModelConfig,
  key: Key,
  value: AgentModelConfig[Key],
): AgentModelConfig {
  const models = modelConfig.models ?? { chat: { model_id: '', config: DEFAULT_CHAT_MODEL_CONFIG } }
  return {
    models: {
      ...models,
      chat: {
        ...models.chat,
        config: { ...models.chat.config, [key]: value },
      },
    },
  }
}

export function toAgentMutation(values: AgentValues): AgentMutationValues {
  return {
    name: values.name.trim(),
    description: values.description.trim() || null,
    agent_type: values.agent_type,
    model_config: values.model_config,
    agent_config: values.agent_config,
    prompt: values.prompt,
    tool_ids: values.tool_ids,
    mcp_bindings: values.mcp_bindings,
    skill_ids: values.skill_ids,
  }
}
