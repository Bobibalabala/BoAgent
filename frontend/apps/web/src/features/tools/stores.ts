import { create } from 'zustand'

import { toolService } from './services'
import type { Tool, ToolFilters } from './types'

interface ToolState {
  tools: Tool[]
  isLoading: boolean
  error: string | null
  filters: ToolFilters
  setFilters: (filters: ToolFilters) => void
  fetchTools: (token: string, admin?: boolean) => Promise<void>
  clearError: () => void
}

function toError(error: unknown) {
  return error instanceof Error ? error.message : '工具目录请求失败，请稍后重试'
}

export const useToolStore = create<ToolState>((set) => ({
  tools: [],
  isLoading: false,
  error: null,
  filters: { keyword: '', type: 'all', enabled: 'all' },
  setFilters: (filters) => set({ filters }),
  fetchTools: async (token, admin = false) => {
    set({ isLoading: true, error: null })
    try {
      const data = admin ? await toolService.listAdmin(token) : await toolService.list(token)
      set({ tools: data.items, isLoading: false })
    } catch (error) {
      set({ error: toError(error), isLoading: false })
    }
  },
  clearError: () => set({ error: null }),
}))

export function filterTools(tools: Tool[], filters: ToolFilters) {
  const keyword = filters.keyword.trim().toLowerCase()
  return tools.filter((tool) => {
    if (keyword && !`${tool.name} ${tool.description}`.toLowerCase().includes(keyword)) return false
    if (filters.type !== 'all' && tool.tool_type !== filters.type) return false
    if (filters.enabled === 'enabled' && !tool.enabled) return false
    if (filters.enabled === 'disabled' && tool.enabled) return false
    return true
  })
}
