import { api } from '@/shared/utils/api'

export interface WorkspaceFile {
  path: string
  name: string
  size: number
  media_type: string
  modified_at: number
}

export interface WorkspaceFileList {
  files: WorkspaceFile[]
}

function contentPath(base: string, path: string, download = false) {
  const query = new URLSearchParams({ path })
  if (download) query.set('download', 'true')
  return `${api.baseURL}${base}/workspace/files/content?${query.toString()}`
}

async function readContent(url: string, token: string) {
  const response = await fetch(url, { headers: { Authorization: `Bearer ${token}` } })
  if (!response.ok) throw new Error('工作区文件读取失败')
  return response.blob()
}

export const workspaceService = {
  listDebug(agentId: string, sessionId: string, token: string) {
    return api.get<WorkspaceFileList>(`/agents/${encodeURIComponent(agentId)}/debug-sessions/${encodeURIComponent(sessionId)}/workspace/files`, token)
  },

  listPublished(sessionId: string, token: string) {
    return api.get<WorkspaceFileList>(`/sessions/${encodeURIComponent(sessionId)}/workspace/files`, token)
  },

  loadDebug(agentId: string, sessionId: string, path: string, token: string) {
    return readContent(contentPath(`/agents/${encodeURIComponent(agentId)}/debug-sessions/${encodeURIComponent(sessionId)}`, path), token)
  },

  loadPublished(sessionId: string, path: string, token: string) {
    return readContent(contentPath(`/sessions/${encodeURIComponent(sessionId)}`, path), token)
  },

  downloadDebug(agentId: string, sessionId: string, path: string, token: string) {
    return readContent(contentPath(`/agents/${encodeURIComponent(agentId)}/debug-sessions/${encodeURIComponent(sessionId)}`, path, true), token)
  },

  downloadPublished(sessionId: string, path: string, token: string) {
    return readContent(contentPath(`/sessions/${encodeURIComponent(sessionId)}`, path, true), token)
  },
}
