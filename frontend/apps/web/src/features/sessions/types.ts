export interface SessionListItem {
  session_id: string
  agent_id: string
  agent_name: string | null
  title: string | null
  turn_count: number | null
  created_at: number
  updated_at: number
  last_turn_at: number | null
}

export interface TurnRecord {
  turn_id: string
  agent_id: string
  agent_version_id: string
  turn_index: number
  status: 'running' | 'completed' | 'failed' | 'cancelled' | string
  query: { blocks: ContentBlock[] }
  attachments?: AttachmentRecord[] | null
  assets?: GeneratedAssetRecord[] | null
  answer: { blocks?: ContentBlock[]; tool_calls?: ToolCallRecord[] } | null
  usage: Record<string, number | null> | null
  error_code: string | null
  error_message: string | null
  started_at: number
  completed_at: number | null
}

export interface AttachmentRecord {
  file_id: string
  filename: string
  mime_type: string
  size: number
}

export interface GeneratedAssetRecord {
  asset_id: string
  type: string
  source: string
  filename: string
  mime_type: string
  size: number
}

export interface ContentBlock {
  type: string
  text?: string
  asset_id?: string
  [key: string]: unknown
}

export interface ToolCallRecord {
  call_id?: string
  name?: string
  arguments?: unknown
  result?: unknown
  status?: string
  duration_ms?: number
}

export interface SessionDetail extends SessionListItem {
  turns: TurnRecord[]
  turn_total: number
}

export interface SessionPage {
  items: SessionListItem[]
  total: number
}

export interface SessionListParams {
  agent_id?: string
  created_from?: number
  created_to?: number
  page: number
  page_size: number
}

export interface SessionTurnPageParams {
  page: number
  page_size: number
}

export interface AgentFilterOption {
  agent_id: string
  name: string
}

export interface AgentFilterPage {
  items: AgentFilterOption[]
  total: number
}
