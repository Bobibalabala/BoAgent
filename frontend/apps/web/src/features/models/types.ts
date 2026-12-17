export type ProbeStatus = 'unknown' | 'running' | 'succeeded' | 'partial' | 'failed'
export type ProbeItemStatus = 'supported' | 'unsupported' | 'error' | 'skipped'
export type ModelProvider = 'openai' | 'openai_compatible' | 'anthropic' | 'ollama' | 'custom' | 'google' | 'xai'
export type ModelKind = 'chat' | 'embedding' | 'image'

export interface CapabilityOperation {
  name: string
  input_modalities: string[]
  output_modalities: string[]
}

export interface ConfirmedCapabilities {
  operations: CapabilityOperation[]
  confirmed_by?: string | null
  confirmed_at?: number | null
  confirmation_note?: string | null
}

export interface ProbeItem {
  status: ProbeItemStatus
  supported: boolean | null
  latency_ms?: number | null
  error?: string | null
}

export interface ProbeResult {
  text: ProbeItem
  vision: ProbeItem
  image_generation?: ProbeItem
  image_editing?: ProbeItem
}

export interface ModelSummary {
  model_id: string
  provider: string
  model_kind: string
  model_name: string
  model_alias: string
  description: string | null
  enabled: boolean
  tags: string[]
  probe_status: ProbeStatus
  confirmed_capabilities: ConfirmedCapabilities
  last_probe_at: number | null
}

export interface AdminModel extends ModelSummary {
  base_url: string
  credential_configured: boolean
  credential_preview: string | null
  probe_result: ProbeResult | null
  last_probe_error: string | null
  deleted_at: number | null
}

export interface ModelFormValues {
  provider: ModelProvider
  model_kind: ModelKind
  base_url?: string
  model_name: string
  model_alias: string
  description: string
  api_key: string
  tags: string[]
}

export interface ModelFilters {
  keyword?: string
  provider?: string
  tag?: string
  vision?: boolean
  enabled?: boolean
  probe_status?: string
}
