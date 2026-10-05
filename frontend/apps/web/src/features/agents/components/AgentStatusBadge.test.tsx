import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { AgentStatusBadge } from './AgentStatusBadge'

describe('AgentStatusBadge', () => {
  it('renders the localized draft status', () => {
    render(<AgentStatusBadge status="draft" />)
    expect(screen.getByText('草稿')).toBeInTheDocument()
  })
})
