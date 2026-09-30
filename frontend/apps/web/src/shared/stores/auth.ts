import { create } from 'zustand'

import { authService } from '@/shared/services/auth'
import { ACCESS_TOKEN_KEY } from '@/shared/types/auth'
import type { LoginData, PublicUser } from '@/shared/types/auth'
import { ApiError } from '@/shared/utils/api'

interface AuthState {
  accessToken: string | null
  user: PublicUser | null
  isInitialized: boolean
  isLoading: boolean
  login: (data: LoginData) => void
  restoreSession: () => Promise<void>
  logout: () => void
}

function readToken() {
  return window.localStorage.getItem(ACCESS_TOKEN_KEY)
}

function clearStoredSession() {
  window.localStorage.removeItem(ACCESS_TOKEN_KEY)
}

export const useAuthStore = create<AuthState>((set) => ({
  accessToken: null,
  user: null,
  isInitialized: false,
  isLoading: false,

  login: ({ access_token, user }) => {
    window.localStorage.setItem(ACCESS_TOKEN_KEY, access_token)
    set({ accessToken: access_token, user, isInitialized: true })
  },

  restoreSession: async () => {
    const token = readToken()
    if (!token) {
      set({ isInitialized: true, isLoading: false })
      return
    }

    set({ accessToken: token, isLoading: true })
    try {
      const user = await authService.getCurrentUser(token)
      set({ accessToken: token, user, isInitialized: true, isLoading: false })
    } catch (error) {
      if (error instanceof ApiError && error.status !== 401 && error.status !== 403) {
        set({ isInitialized: true, isLoading: false })
        return
      }
      clearStoredSession()
      set({ accessToken: null, user: null, isInitialized: true, isLoading: false })
    }
  },

  logout: () => {
    clearStoredSession()
    set({ accessToken: null, user: null, isInitialized: true, isLoading: false })
  },
}))
