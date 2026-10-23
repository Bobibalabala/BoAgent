import type { ApiEnvelope, ApiErrorDetails } from '@/shared/types/auth'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1'

export class ApiError extends Error implements ApiErrorDetails {
  readonly status: number
  readonly code: number

  constructor({ status, code, message }: ApiErrorDetails) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
  }
}

interface RequestOptions extends RequestInit {
  token?: string | null
}

function getErrorMessage(status: number, code: number, message: string) {
  if (status === 401 || code === 40100) return '用户名或密码错误'
  if (code === 40901) return '模型已禁用或已删除'
  if (code === 40902) return '模型能力尚未确认'
  if (status === 400 || code === 40000) return message || '请检查输入内容'
  if (status === 409 || code === 40900) return message || '请求状态冲突，请检查后重试'
  if (status === 422 || code === 42200) return '请检查输入内容'
  if (status >= 500) return '服务暂时不可用，请稍后重试'
  return message || '请求失败，请稍后重试'
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { token, headers, ...init } = options
  const requestHeaders = new Headers(headers)
  requestHeaders.set('Accept', 'application/json')

  if (init.body && !(init.body instanceof FormData) && !requestHeaders.has('Content-Type')) {
    requestHeaders.set('Content-Type', 'application/json')
  }
  if (token) {
    requestHeaders.set('Authorization', `Bearer ${token}`)
  }

  let response: Response
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers: requestHeaders,
    })
  } catch {
    throw new ApiError({ status: 0, code: 0, message: '无法连接服务，请稍后重试' })
  }

  let envelope: ApiEnvelope<T> | null = null
  try {
    envelope = (await response.json()) as ApiEnvelope<T>
  } catch {
    throw new ApiError({
      status: response.status,
      code: response.status * 100,
      message: getErrorMessage(response.status, response.status * 100, ''),
    })
  }

  if (!response.ok || envelope.code !== 0 || envelope.data === null) {
    throw new ApiError({
      status: response.status,
      code: envelope.code,
      message: getErrorMessage(response.status, envelope.code, envelope.message),
    })
  }

  return envelope.data
}

export const api = {
  baseURL: API_BASE_URL,
  get<T>(path: string, token?: string | null) {
    return request<T>(path, { method: 'GET', token })
  },
  post<T>(path: string, data?: unknown, token?: string | null) {
    return request<T>(path, {
      method: 'POST',
      body: data === undefined ? undefined : JSON.stringify(data),
      token,
    })
  },
  postForm<T>(path: string, data: FormData, token?: string | null) {
    return request<T>(path, {
      method: 'POST',
      body: data,
      token,
    })
  },
  put<T>(path: string, data?: unknown, token?: string | null) {
    return request<T>(path, {
      method: 'PUT',
      body: data === undefined ? undefined : JSON.stringify(data),
      token,
    })
  },
  patch<T>(path: string, data?: unknown, token?: string | null) {
    return request<T>(path, {
      method: 'PATCH',
      body: data === undefined ? undefined : JSON.stringify(data),
      token,
    })
  },
  delete<T>(path: string, token?: string | null) {
    return request<T>(path, { method: 'DELETE', token })
  },
}
