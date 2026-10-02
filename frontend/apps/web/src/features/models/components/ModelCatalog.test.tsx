import { describe, expect, it } from 'vitest'

import { render, screen } from '@testing-library/react'

import { ModelCatalog } from './ModelCatalog'

const model = {
  model_id: 'model.1', provider: 'openai', model_kind: 'chat', model_name: 'gpt', model_alias: 'GPT', description: null, enabled: true, tags: ['推荐'], probe_status: 'succeeded' as const, confirmed_capabilities: { operations: [{ name: 'chat', input_modalities: ['text', 'image'], output_modalities: ['text'] }] }, last_probe_at: 1,
}

describe('ModelCatalog', () => {
  it('shows confirmed capabilities without sensitive connection details', () => {
    render(<ModelCatalog models={[model]} isLoading={false} />)
    expect(screen.getByText('视觉')).toBeInTheDocument()
    expect(screen.queryByText('推荐')).not.toBeInTheDocument()
    expect(screen.queryByText(/base_url|api_key/i)).not.toBeInTheDocument()
  })

  it('shows an empty state', () => {
    render(<ModelCatalog models={[]} isLoading={false} />)
    expect(screen.getByText('没有匹配的模型')).toBeInTheDocument()
  })
})
