export type McpTransport = 'sse' | 'streamable_http' | 'stdio'

/**
 * MCP 连接配置。
 *
 * 与后端 MCPCreateRequest/MCPResponse 保持扁平结构一致：
 * url/command/args/cwd/env/headers/auth_config/timeout/enabled 都在顶层，
 * 不使用嵌套 config 字段。
 */
export interface McpConfig {
  url?: string | null
  command?: string | null
  args?: string[]
  cwd?: string | null
  env?: Record<string, string>
  headers?: Record<string, string>
  auth_config?: Record<string, unknown> | null
  timeout?: number
  enabled?: boolean
}

export interface Mcp extends McpConfig {
  mcp_id: string
  name: string
  description: string | null
  tool_namespace: string
  transport: McpTransport
  credential_configured: boolean
  created_at?: number
  updated_at?: number
}

export interface McpListParams {
  keyword?: string
  page?: number
  page_size?: number
}

export interface McpListResponse {
  items: Mcp[]
  total: number
}

export interface McpFormValues {
  name: string
  description: string
  tool_namespace: string
  transport: McpTransport
  config: McpConfig
}

/** 提交时拍平 McpFormValues，匹配后端 MCPCreateRequest/MCPUpdateRequest 的扁平契约。 */
export function mcpFormToPayload(values: McpFormValues) {
  const { name, description, tool_namespace, transport, config } = values
  return {
    name: name.trim(),
    description: description.trim() || undefined,
    tool_namespace: tool_namespace.trim() || undefined,
    transport,
    url: config.url || undefined,
    command: config.command || undefined,
    args: config.args ?? [],
    cwd: config.cwd || undefined,
    env: config.env ?? {},
    headers: config.headers ?? {},
    auth_config: config.auth_config ?? {},
    timeout: config.timeout ?? 30,
    enabled: config.enabled ?? true,
  }
}

/** 从后端扁平响应重建表单值。 */
export function mcpToFormValues(mcp: Mcp): McpFormValues {
  return {
    name: mcp.name,
    description: mcp.description ?? '',
    tool_namespace: mcp.tool_namespace,
    transport: mcp.transport,
    config: {
      url: mcp.url ?? '',
      command: mcp.command ?? '',
      args: mcp.args ?? [],
      cwd: mcp.cwd ?? '',
      env: mcp.env ?? {},
      headers: mcp.headers ?? {},
      auth_config: mcp.auth_config ?? null,
      timeout: mcp.timeout ?? 30,
      enabled: mcp.enabled,
    },
  }
}

export interface McpUpdateRequest extends Partial<Omit<McpFormValues, 'config'>> {
  config?: Partial<McpConfig>
}

export interface McpTool {
  name: string
  description: string
  input_schema: Record<string, unknown>
}

export interface McpDiscoveryResponse {
  mcp_id: string
  tools: McpTool[]
}

export interface McpBinding {
  mcp_id: string
  allowed_tools: string[]
}

export function isMcpWildcard(binding: McpBinding) {
  return binding.allowed_tools.length === 1 && binding.allowed_tools[0] === '*'
}

export function normalizeMcpBindings(bindings: McpBinding[] | undefined, legacyIds: string[] = []) {
  if (bindings?.length) return bindings.map((binding) => ({ mcp_id: binding.mcp_id, allowed_tools: [...binding.allowed_tools] }))
  return legacyIds.map((mcp_id) => ({ mcp_id, allowed_tools: ['*'] }))
}

export function maskedMcpConfig(config: McpConfig) {
  const masked = { ...config }
  if (masked.headers) masked.headers = Object.fromEntries(Object.keys(masked.headers).map((key) => [key, '••••••••']))
  if (masked.auth_config) masked.auth_config = Object.fromEntries(Object.keys(masked.auth_config).map((key) => [key, '••••••••']))
  return masked
}
