import { api } from '@/shared/utils/api'
import type {
  LoginData,
  LoginRequest,
  PublicUser,
  RegisterData,
  RegisterRequest,
} from '@/shared/types/auth'

export const authService = {
  login(data: LoginRequest) {
    return api.post<LoginData>('/users/login', data)
  },
  register(data: RegisterRequest) {
    return api.post<RegisterData>('/users/register', data)
  },
  getCurrentUser(token: string) {
    return api.get<PublicUser>('/users/me', token)
  },
}
