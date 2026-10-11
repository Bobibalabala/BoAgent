import { api } from '@/shared/utils/api'

import type { ToolFormValues } from './types'
import type { Tool } from './types'
import type { ToolCatalogResponse } from './types'
import type { ToolListParams } from './types'
import type { ToolListResponse } from './types'
import type { ToolTestArguments } from './types'
import type { ToolTestResult } from './types'
import type { ToolUpdateRequest } from './types'

function toQuery(params: ToolListParams = {}) {
  const query = new URLSearchParams()
  if (params.keyword?.trim()) query.set('keyword', params.keyword.trim())
  if (params.page) query.set('page', String(params.page))
  if (params.page_size) query.set('page_size', String(params.page_size))
  const value = query.toString()
  return value ? `?${value}` : ''
}

export const toolService = {
  list(token: string, params: ToolListParams = {}) {
    return api.get<ToolCatalogResponse>(`/tools/${toQuery(params)}`, token)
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
