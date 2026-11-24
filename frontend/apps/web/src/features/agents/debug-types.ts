export type DebugEventKind =
  | 'turn.started'
  | 'message.started'
  | 'message.delta'
  | 'message.completed'
  | 'usage'
  | 'tool.call.started'
  | 'tool.call.delta'
  | 'tool.call.completed'
  | 'tool.message'
  | 'turn.completed'
  | 'turn.failed'
  | 'turn.cancelled'

export interface DebugEventData {
  agent_id?: string
  agent_type?: string
  version?: string
  message_id?: string
  run_id?: string
  role?: string
  content_delta?: string
  reasoning_delta?: string
  content?: unknown
  tool_calls?: unknown[]
  finish_reason?: string | null
  tool_call_id?: string
  call_id?: string
  index?: number
  name?: string
  arguments_delta?: string
  arguments?: Record<string, unknown>
  input?: unknown
  output?: unknown
  message?: {
    content?: unknown
    tool_call_id?: string | null
    name?: string | null
  }
  tool_call_deltas?: Array<{
    call_id?: string
    id?: string
    name?: string
    args?: string
    arguments_delta?: string
    index?: number
  }>
  status?: string
  error_code?: string
  message_text?: string
  retryable?: boolean
  input_tokens?: number | null
  output_tokens?: number | null
  total_tokens?: number | null
  reasoning_tokens?: number | null
  final?: boolean
  [key: string]: unknown
}

export interface DebugEventEnvelope {
  event_id: string
  turn_id: string
  session_id: string
  event_seq: number
  kind: DebugEventKind | string
  data: DebugEventData
  timestamp: string
}

export interface DebugRequest {
  message?: string
  blocks?: Array<{ type: 'text'; text: string } | { type: 'file' | 'image'; file_id: string }>
  session_id?: string
}

export interface DebugUsage {
  input_tokens?: number | null
  output_tokens?: number | null
  total_tokens?: number | null
  reasoning_tokens?: number | null
  final?: boolean
}

export interface HumanDebugMessage {
  id: string
  kind: 'human'
  content: string
  attachments?: import('./attachment-service').AttachmentMetadata[]
}

export interface AssistantDebugMessage {
  id: string
  kind: 'assistant'
  messageId?: string
  turnId?: string
  content: string
  finishReason?: string | null
  status: 'streaming' | 'completed'
}

export interface ReasoningDebugMessage {
  id: string
  kind: 'reasoning'
  turnId?: string
  content: string
  collapsed: boolean
}

export interface ImageDebugMessage {
  id: string
  kind: 'image'
  turnId?: string
  sessionId?: string
  assetId: string
  filename: string
  mimeType: string
}

export interface ToolCallDebugMessage {
  id: string
  kind: 'tool-call'
  turnId?: string
  messageId?: string
  callId: string
  index?: number
  name?: string
  argumentsText: string
  arguments?: Record<string, unknown>
  result?: string
  status: 'streaming' | 'running' | 'completed' | 'failed'
}

export interface ToolResultDebugMessage {
  id: string
  kind: 'tool-result'
  turnId?: string
  callId?: string
  name?: string
  content: string
  status: 'completed' | 'failed'
}

export interface StatusDebugMessage {
  id: string
  kind: 'status'
  turnId?: string
  status: 'completed' | 'failed' | 'cancelled' | 'error'
  content: string
}

export type DebugMessage =
  | HumanDebugMessage
  | AssistantDebugMessage
  | ReasoningDebugMessage
  | ImageDebugMessage
  | ToolCallDebugMessage
  | ToolResultDebugMessage
  | StatusDebugMessage

export interface DebugState {
  messages: DebugMessage[]
  sessionId: string | null
  turnId: string | null
  usage: DebugUsage | null
  isRunning: boolean
  error: string | null
  hasUnreadOutput: boolean
}

export const initialDebugState: DebugState = {
  messages: [],
  sessionId: null,
  turnId: null,
  usage: null,
  isRunning: false,
  error: null,
  hasUnreadOutput: false,
}

export class DebugProtocolError extends Error {
  constructor(message = '调试流协议错误') {
    super(message)
    this.name = 'DebugProtocolError'
  }
}
