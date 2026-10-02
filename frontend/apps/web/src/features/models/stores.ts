import { create } from 'zustand'

import { modelService } from './services'
import type { AdminModel, ModelFilters, ModelSummary } from './types'

interface ModelState {
  models: ModelSummary[]
  adminModels: AdminModel[]
  isLoading: boolean
  error: string | null
  filters: ModelFilters
  setFilters: (filters: ModelFilters) => void
  fetchModels: (token: string) => Promise<void>
  fetchAdminModels: (token: string) => Promise<void>
  clearError: () => void
}

function toError(error: unknown) {
  return error instanceof Error ? error.message : '模型请求失败，请稍后重试'
}

export const useModelStore = create<ModelState>((set, get) => ({
  models: [],
  adminModels: [],
  isLoading: false,
  error: null,
  filters: {},

  setFilters: (filters) => set({ filters }),

  fetchModels: async (token) => {
    set({ isLoading: true, error: null })
    try {
      const data = await modelService.list(get().filters, token)
      set({ models: data.items, isLoading: false })
    } catch (error) {
      set({ error: toError(error), isLoading: false })
    }
  },

  fetchAdminModels: async (token) => {
    set({ isLoading: true, error: null })
    try {
      const data = await modelService.listAdmin(get().filters, token)
      set({ adminModels: data.items, isLoading: false })
    } catch (error) {
      set({ error: toError(error), isLoading: false })
    }
  },

  clearError: () => set({ error: null }),
}))
