import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { AppSidebar } from './AppSidebar'

const user = { user_id: 'u1', username: 'alice', email: null, nickname: 'Alice', role: 'admin', status: 1 }

vi.mock('@/shared/stores/auth', () => ({
  useAuthStore: (selector: (state: { user: typeof user }) => unknown) => selector({ user }),
}))

describe('AppSidebar', () => {
  beforeEach(() => {
    window.matchMedia = vi.fn().mockReturnValue({
      matches: false,
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
    })
  })

  it('renders expanded navigation with tooltip metadata', () => {
    render(<MemoryRouter><AppSidebar /></MemoryRouter>)
    expect(screen.getByText('Agent 管理')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Agent 管理' })).toHaveAttribute('data-tooltip', 'Agent 管理')
    expect(screen.getByRole('button', { name: '收缩侧栏' })).toBeInTheDocument()
  })

  it('toggles collapsed class and arrow accessible label', async () => {
    const userEventInstance = userEvent.setup()
    const { container } = render(<MemoryRouter><AppSidebar /></MemoryRouter>)
    await userEventInstance.click(screen.getByRole('button', { name: '收缩侧栏' }))
    expect(container.querySelector('aside')).toHaveClass('is-collapsed')
    expect(screen.getByRole('button', { name: '展开侧栏' })).toBeInTheDocument()
  })
})
