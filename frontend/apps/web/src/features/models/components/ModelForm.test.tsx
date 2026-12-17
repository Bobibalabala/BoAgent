import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import { ModelForm } from './ModelForm'

describe('ModelForm duplicate mode', () => {
  it('pre-fills configuration and submits changed model name without an api key', async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined)
    render(
      <ModelForm
        mode="duplicate"
        initialValues={{
          provider: 'openai_compatible',
          model_kind: 'chat',
          base_url: 'https://example.com/v1',
          model_name: 'source-copy',
          model_alias: 'Source copy',
          description: '',
          tags: ['vision'],
          api_key: '',
        }}
        isSubmitting={false}
        onSubmit={onSubmit}
        onCancel={vi.fn()}
      />,
    )

    expect(screen.getByDisplayValue('source-copy')).toBeInTheDocument()
    expect(screen.getByText('复制时由服务端沿用已配置密钥，无需重新输入。')).toBeInTheDocument()
    expect(screen.getByText('副本默认禁用，需要重新探测并确认能力后才能开放。')).toBeInTheDocument()
    expect(screen.getByRole('option', { name: '图像模型（生图 / 编辑）' })).toBeInTheDocument()
    fireEvent.change(screen.getByDisplayValue('source-copy'), { target: { value: 'new-model-name' } })
    fireEvent.click(screen.getByRole('button', { name: /保存/ }))

    expect(await onSubmit).toHaveBeenCalledWith(expect.objectContaining({
      model_name: 'new-model-name',
      base_url: 'https://example.com/v1',
      tags: ['vision'],
      api_key: '',
    }))
  })
})
