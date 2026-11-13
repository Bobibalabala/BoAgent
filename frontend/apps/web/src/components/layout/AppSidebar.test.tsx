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
    expect(screen.getByRole('link', { name: '会话管理' })).toHaveAttribute('href', '/sessions')
    expect(screen.getByRole('button', { name: '收缩侧栏' })).toBeInTheDocument()
  })

  it('places the dashboard entry first in the workspace group', () => {
    render(<MemoryRouter><AppSidebar /></MemoryRouter>)
    const links = screen.getAllByRole('link')
    expect(links[0]).toHaveTextContent('总览')
    expect(links[0]).toHaveAttribute('href', '/')
  })

  it('highlights only the dashboard entry on the root route', () => {
    render(<MemoryRouter initialEntries={['/']}><AppSidebar /></MemoryRouter>)
    expect(screen.getByRole('link', { name: '总览' })).toHaveClass('is-active')
    expect(screen.getByRole('link', { name: 'Agent 管理' })).not.toHaveClass('is-active')
  })

  it('does not highlight the dashboard entry on other routes', () => {
    render(<MemoryRouter initialEntries={['/agents']}><AppSidebar /></MemoryRouter>)
    expect(screen.getByRole('link', { name: '总览' })).not.toHaveClass('is-active')
    expect(screen.getByRole('link', { name: 'Agent 管理' })).toHaveClass('is-active')
  })

  it('toggles collapsed class and arrow accessible label', async () => {
    const userEventInstance = userEvent.setup()
    const { container } = render(<MemoryRouter><AppSidebar /></MemoryRouter>)
    await userEventInstance.click(screen.getByRole('button', { name: '收缩侧栏' }))
    expect(container.querySelector('aside')).toHaveClass('is-collapsed')
    expect(screen.getByRole('button', { name: '展开侧栏' })).toBeInTheDocument()
  })
})
