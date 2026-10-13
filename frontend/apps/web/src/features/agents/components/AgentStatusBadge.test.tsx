import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { AgentStatusBadge } from './AgentStatusBadge'

describe('AgentStatusBadge', () => {
  it('renders a contextual draft label when provided', () => {
    render(<AgentStatusBadge status="draft" draftLabel="待发布" />)
    expect(screen.getByText('待发布')).toBeInTheDocument()
    expect(screen.queryByText('草稿')).not.toBeInTheDocument()
  })
})
