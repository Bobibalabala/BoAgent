import { api } from '@/shared/utils/api'

export interface AttachmentMetadata {
  file_id: string
  session_id: string
  filename: string
  mime_type: string
  size: number
}

export interface AttachmentUploadResponse extends AttachmentMetadata {}

export const attachmentService = {
  upload(agentId: string, file: File, token: string, sessionId?: string, mode: 'published' | 'debug' = 'published') {
    const form = new FormData()
    form.set('file', file)
    form.set('mode', mode)
    if (sessionId) form.set('session_id', sessionId)
    return api.postForm<AttachmentUploadResponse>(
      `/agents/${encodeURIComponent(agentId)}/sessions/attachments`,
      form,
      token,
    )
  },

  imageContentUrl(agentId: string, sessionId: string, fileId: string, mode: 'published' | 'debug' = 'published') {
    const query = mode === 'debug' ? '?mode=debug' : ''
    return `${api.baseURL}/agents/${encodeURIComponent(agentId)}/sessions/${encodeURIComponent(sessionId)}/attachments/${encodeURIComponent(fileId)}/content${query}`
  },

  async loadImage(agentId: string, sessionId: string, fileId: string, token: string, mode: 'published' | 'debug' = 'published') {
    const response = await fetch(this.imageContentUrl(agentId, sessionId, fileId, mode), {
      headers: { Authorization: `Bearer ${token}` },
    })
    if (!response.ok) throw new Error('图片加载失败')
    return URL.createObjectURL(await response.blob())
  },
}
