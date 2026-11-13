import { api } from '@/shared/utils/api'

import type { AgentFilterOption, AgentFilterPage, SessionDetail, SessionListParams, SessionPage, SessionTurnPageParams } from './types'

function toQuery(params: SessionListParams) {
  const query = new URLSearchParams()
  if (params.agent_id) query.set('agent_id', params.agent_id)
  if (params.created_from !== undefined) query.set('created_from', String(params.created_from))
  if (params.created_to !== undefined) query.set('created_to', String(params.created_to))
  query.set('page', String(params.page))
  query.set('page_size', String(params.page_size))
  return query.toString()
}

export const sessionService = {
  list(params: SessionListParams, token: string) {
    return api.get<SessionPage>(`/sessions?${toQuery(params)}`, token)
  },

  get(sessionId: string, params: SessionTurnPageParams, token: string) {
    const query = new URLSearchParams({
      page: String(params.page),
      page_size: String(params.page_size),
    })
    return api.get<SessionDetail>(`/sessions/${encodeURIComponent(sessionId)}?${query}`, token)
  },

  async listAgentOptions(token: string): Promise<AgentFilterOption[]> {
    const pageSize = 100
    const firstPage = await api.get<AgentFilterPage>(`/agents/?page=1&page_size=${pageSize}`, token)
    const pages = Math.ceil(firstPage.total / pageSize)
    const rest = await Promise.all(
      Array.from({ length: Math.max(0, pages - 1) }, (_, index) =>
        api.get<AgentFilterPage>(`/agents/?page=${index + 2}&page_size=${pageSize}`, token),
      ),
    )
    return [firstPage, ...rest].flatMap((page) => page.items)
  },
}
