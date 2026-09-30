export interface PublicUser {
  user_id: string
  username: string
  email: string | null
  nickname: string
  role: string
  status: number
  created_at?: number
  updated_at?: number
}

export interface LoginRequest {
  username: string
  password: string
}

export interface RegisterRequest {
  username: string
  password: string
  email?: string
  nickname?: string
}

export interface LoginData {
  access_token: string
  token_type: string
  user: PublicUser
}

export interface RegisterData {
  user: PublicUser
}

export interface ApiEnvelope<T> {
  code: number
  message: string
  request_id: string
  data: T | null
  timestamp: string
}

export interface ApiErrorDetails {
  status: number
  code: number
  message: string
}

export const ACCESS_TOKEN_KEY = 'boagent.access_token'
