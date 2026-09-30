import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { describe, expect, it } from 'vitest'

import { ProtectedRoute } from '@/components/auth/ProtectedRoute'
import { useAuthStore } from '@/shared/stores/auth'

function renderRoute() {
  return render(
    <MemoryRouter initialEntries={['/workspace']}>
      <Routes>
        <Route path="/workspace" element={<ProtectedRoute><p>workspace</p></ProtectedRoute>} />
        <Route path="/login" element={<p>login</p>} />
      </Routes>
    </MemoryRouter>,
  )
}

describe('ProtectedRoute', () => {
  it('redirects when there is no authenticated user', () => {
    useAuthStore.setState({ isInitialized: true, user: null, accessToken: null })
    renderRoute()
    expect(screen.getByText('login')).toBeInTheDocument()
  })

  it('renders protected content for an authenticated user', () => {
    useAuthStore.setState({
      isInitialized: true,
      accessToken: 'token',
      user: { user_id: 'user-1', username: 'alice', email: null, nickname: 'alice', role: 'user', status: 1 },
    })
    renderRoute()
    expect(screen.getByText('workspace')).toBeInTheDocument()
  })
})
