import { api } from '@/shared/utils/api'

import type { AdminModel, ModelFilters, ModelFormValues, ModelSummary } from './types'

function toQuery(filters: ModelFilters) {
  const query = new URLSearchParams()
  if (filters.keyword?.trim()) query.set('keyword', filters.keyword.trim())
  const value = query.toString()
  return value ? `?${value}` : ''
}

interface ModelListResponse<T> {
  items: T[]
}

export const modelService = {
  list(filters: ModelFilters, token: string) {
    return api.get<ModelListResponse<ModelSummary>>(`/models/${toQuery(filters)}`, token)
  },

  listAdmin(filters: ModelFilters, token: string) {
    return api.get<ModelListResponse<AdminModel>>(`/models/admin${toQuery(filters)}`, token)
  },

  create(values: ModelFormValues, token: string) {
    return api.post<AdminModel>('/models/admin', values, token)
  },

  duplicate(modelId: string, values: Partial<ModelFormValues>, token: string) {
    const { api_key: _apiKey, ...payload } = values
    return api.post<AdminModel>(`/models/admin/${modelId}/duplicate`, payload, token)
  },

  update(modelId: string, values: Partial<ModelFormValues>, token: string) {
    const payload = values.api_key ? values : { ...values, api_key: undefined }
    return api.patch<AdminModel>(`/models/admin/${modelId}`, payload, token)
  },

  probe(modelId: string, token: string) {
    return api.post<AdminModel>(`/models/admin/${modelId}/probe`, undefined, token)
  },

  confirm(
    modelId: string,
    operations: AdminModel['confirmed_capabilities']['operations'],
    confirmation_note: string,
    token: string,
  ) {
    return api.post<AdminModel>(
      `/models/admin/${modelId}/confirm`,
      { operations, confirmation_note },
      token,
    )
  },

  setEnabled(modelId: string, enabled: boolean, token: string) {
    return api.post<AdminModel>(
      `/models/admin/${modelId}/${enabled ? 'enable' : 'disable'}`,
      undefined,
      token,
    )
  },

  remove(modelId: string, token: string) {
    return api.delete<AdminModel>(`/models/admin/${modelId}`, token)
  },
}
