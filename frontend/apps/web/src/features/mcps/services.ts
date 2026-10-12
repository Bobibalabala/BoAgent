import { api } from '@/shared/utils/api'

import type { Mcp, McpDiscoveryResponse, McpFormValues, McpListParams, McpListResponse } from './types'
import { mcpFormToPayload } from './types'

function toQuery(params: McpListParams = {}) {
  const query = new URLSearchParams()
  if (params.keyword?.trim()) query.set('keyword', params.keyword.trim())
  if (params.page) query.set('page', String(params.page))
  if (params.page_size) query.set('page_size', String(params.page_size))
  const value = query.toString()
  return value ? `?${value}` : ''
}

export const mcpService = {
  list(token: string, params: McpListParams = {}) {
    return api.get<McpListResponse>(`/mcps/${toQuery(params)}`, token)
  },
  get(mcpId: string, token: string) {
    return api.get<Mcp>(`/mcps/${encodeURIComponent(mcpId)}`, token)
  },
  create(values: McpFormValues, token: string) {
    return api.post<Mcp>('/mcps/', mcpFormToPayload(values), token)
  },
  update(mcpId: string, values: McpFormValues, token: string) {
    return api.patch<Mcp>(`/mcps/${encodeURIComponent(mcpId)}`, mcpFormToPayload(values), token)
  },
  setEnabled(mcpId: string, enabled: boolean, token: string) {
    return api.post<Mcp>(`/mcps/${encodeURIComponent(mcpId)}/${enabled ? 'enable' : 'disable'}`, undefined, token)
  },
  remove(mcpId: string, token: string) {
    return api.delete<Mcp>(`/mcps/${encodeURIComponent(mcpId)}`, token)
  },
  discover(mcpId: string, token: string) {
    return api.post<McpDiscoveryResponse>(`/mcps/${encodeURIComponent(mcpId)}/discover`, undefined, token)
  },
}
