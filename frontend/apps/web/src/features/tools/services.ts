import { api } from '@/shared/utils/api'

import type { Tool, ToolFormValues, ToolListResponse, ToolTestArguments, ToolTestResult, ToolUpdateRequest } from './types'

export const toolService = {
  list(token: string) {
    return api.get<ToolListResponse>('/tools/', token)
  },

  listAdmin(token: string) {
    return api.get<ToolListResponse>('/tools/admin', token)
  },

  get(toolId: string, token: string) {
    return api.get<Tool>(`/tools/${encodeURIComponent(toolId)}`, token)
  },

  getAdmin(toolId: string, token: string) {
    return api.get<Tool>(`/tools/admin/${encodeURIComponent(toolId)}`, token)
  },

  create(values: ToolFormValues, token: string) {
    return api.post<Tool>('/tools/admin', values, token)
  },

  update(toolId: string, values: ToolUpdateRequest, token: string) {
    return api.patch<Tool>(`/tools/admin/${encodeURIComponent(toolId)}`, values, token)
  },

  setEnabled(toolId: string, enabled: boolean, token: string) {
    return api.post<Tool>(`/tools/admin/${encodeURIComponent(toolId)}/${enabled ? 'enable' : 'disable'}`, undefined, token)
  },

  test(toolId: string, values: ToolTestArguments, token: string) {
    return api.post<ToolTestResult>(`/tools/admin/${encodeURIComponent(toolId)}/test`, values, token)
  },
}
