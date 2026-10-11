import type { ApiError } from '@/shared/utils/api'

export type ToolType = 'builtin' | 'http'
export type HttpMethod = 'GET' | 'POST' | 'PATCH' | 'PUT' | 'DELETE'
export type HttpParameterType = 'string' | 'integer' | 'number' | 'boolean'
export type HttpParameterLocation = 'query' | 'path' | 'header' | 'json'
export type ResponseMode = 'auto' | 'json' | 'text' | 'bytes'

export interface ToolParameter {
  name: string
  description: string
  type: HttpParameterType
  required: boolean
  default?: unknown
}

export interface ToolConfig {
  url?: string
  method?: HttpMethod
  parameters?: ToolParameter[]
  parameter_mapping?: Record<string, { location: HttpParameterLocation; name: string }>
  headers?: Record<string, string>
  auth?: Record<string, unknown> | null
  response_mode?: ResponseMode
  timeout?: number
}

export interface Tool {
  tool_id: string
  tool_type: ToolType
  name: string
  description: string
  input_schema: Record<string, unknown>
  config: ToolConfig
  enabled: boolean
  implementation_available: boolean
  version: number
}

export interface ToolCatalogItem {
  tool_id: string
  tool_type: ToolType
  name: string
  description: string
  enabled: boolean
  implementation_available: boolean
  version: number
}

export interface ToolListParams {
  keyword?: string
  page?: number
  page_size?: number
}

export interface ToolListResponse {
  items: Tool[]
  total: number
}

export interface ToolCatalogResponse {
  items: ToolCatalogItem[]
  total: number
}

export interface ToolFormValues {
  name: string
  description: string
  config: Required<Pick<ToolConfig, 'url' | 'method' | 'parameters' | 'parameter_mapping' | 'headers' | 'response_mode' | 'timeout'>>
}

export interface ToolTestResult {
  tool_id: string
  success: boolean
  status_code: number | null
  duration_ms: number
  response: unknown
  truncated: boolean
  error: string | null
}

export interface ToolUpdateRequest {
  name?: string
  description?: string
  config?: ToolFormValues['config']
}

export interface ToolTestArguments {
  arguments: Record<string, unknown>
}

export interface ToolFilters {
  keyword: string
  type: 'all' | ToolType
  enabled: 'all' | 'enabled' | 'disabled'
}

export function toolParameters(tool: Tool) {
  return tool.config.parameters ?? []
}

export function getToolError(error: unknown, fallback = '工具请求失败，请稍后重试') {
  return error instanceof Error ? error.message : fallback
}

export type ToolApiError = ApiError
