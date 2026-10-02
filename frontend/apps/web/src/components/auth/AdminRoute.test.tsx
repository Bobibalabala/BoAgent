import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { describe, expect, it } from 'vitest'

import { AdminRoute } from '@/components/auth/AdminRoute'
import { useAuthStore } from '@/shared/stores/auth'

function renderRoute(role: string) {
  useAuthStore.setState({
    user: {
      user_id: 'user.1',
      username: 'user',
      nickname: 'User',
      email: null,
      role,
      status: 1,
    },
  })
  return render(
    <MemoryRouter initialEntries={['/admin/models']}>
      <Routes>
        <Route
          path="/admin/models"
          element={<AdminRoute><div>admin content</div></AdminRoute>}
        />
        <Route path="/models" element={<div>catalog</div>} />
      </Routes>
    </MemoryRouter>,
  )
}

describe('AdminRoute', () => {
  it('renders content for admins', () => {
    renderRoute('admin')
    expect(screen.getByText('admin content')).toBeInTheDocument()
  })

  it('redirects normal users to the model catalog', () => {
    renderRoute('user')
    expect(screen.getByText('catalog')).toBeInTheDocument()
  })
})
