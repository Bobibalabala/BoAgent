import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { ProbeResultPanel } from './ProbeResultPanel'

describe('ProbeResultPanel', () => {
  it('shows image generation probe status when returned by the backend', () => {
    render(<ProbeResultPanel result={{
      text: { status: 'skipped', supported: null },
      vision: { status: 'skipped', supported: null },
      image_generation: { status: 'supported', supported: true },
    }} />)

    expect(screen.getByText('图片生成')).toBeInTheDocument()
    expect(screen.getByText('支持')).toBeInTheDocument()
  })
})
