import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { ModelAdminPage } from './model-admin'

const { duplicate, fetchAdminModels } = vi.hoisted(() => ({
  duplicate: vi.fn(),
  fetchAdminModels: vi.fn(),
}))

vi.mock('@/features/models/services', () => ({
  modelService: {
    duplicate,
    create: vi.fn(),
    update: vi.fn(),
    setEnabled: vi.fn(),
    probe: vi.fn(),
    confirm: vi.fn(),
    remove: vi.fn(),
  },
}))

vi.mock('@/features/models/stores', () => ({
  useModelStore: (selector: (state: unknown) => unknown) => selector({
    adminModels: [{
      model_id: 'model.source',
      provider: 'openai_compatible',
      model_kind: 'chat',
      base_url: 'https://example.com/v1',
      model_name: 'source-model',
      model_alias: 'Source Model',
      description: 'source description',
      enabled: true,
      tags: ['vision'],
      probe_status: 'succeeded',
      probe_result: null,
      last_probe_error: null,
      confirmed_capabilities: { operations: [{ name: 'chat', input_modalities: ['text', 'image'], output_modalities: ['text'] }] },
    }],
    filters: {},
    isLoading: false,
    error: null,
    fetchAdminModels,
    setFilters: vi.fn(),
  }),
}))

vi.mock('@/shared/stores/auth', () => ({
  useAuthStore: (selector: (state: unknown) => unknown) => selector({ accessToken: 'token' }),
}))

describe('ModelAdminPage duplicate flow', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    duplicate.mockResolvedValue({ model_id: 'model.copy' })
    fetchAdminModels.mockResolvedValue(undefined)
  })

  it('prefills model fields and creates a copy after changing only model name', async () => {
    render(<ModelAdminPage />)
    fireEvent.click(screen.getByRole('button', { name: '复制 Source Model' }))

    const nameInput = screen.getByDisplayValue('source-model-copy')
    expect(screen.getByDisplayValue('https://example.com/v1')).toBeInTheDocument()
    expect(screen.getByDisplayValue('Source Model 副本')).toBeInTheDocument()
    fireEvent.change(nameInput, { target: { value: 'new-model-name' } })
    fireEvent.click(screen.getByRole('button', { name: /保存/ }))

    await waitFor(() => expect(duplicate).toHaveBeenCalledWith(
      'model.source',
      expect.objectContaining({
        model_name: 'new-model-name',
        model_alias: 'Source Model 副本',
        base_url: 'https://example.com/v1',
      }),
      'token',
    ))
    expect(fetchAdminModels).toHaveBeenCalled()
  })

  it('keeps the duplicate form open and shows an error when creation fails', async () => {
    duplicate.mockRejectedValueOnce(new Error('复制失败'))
    render(<ModelAdminPage />)
    fireEvent.click(screen.getByRole('button', { name: '复制 Source Model' }))
    fireEvent.click(screen.getByRole('button', { name: /保存/ }))

    expect(await screen.findByRole('alert')).toHaveTextContent('复制失败')
    expect(screen.getByDisplayValue('source-model-copy')).toBeInTheDocument()
  })
})

describe('ModelAdminPage capability display', () => {
  it('shows text and vision when chat supports both modalities', () => {
    render(<ModelAdminPage />)
    expect(screen.getByText('文本')).toBeInTheDocument()
    expect(screen.getByText('视觉')).toBeInTheDocument()
  })
})
