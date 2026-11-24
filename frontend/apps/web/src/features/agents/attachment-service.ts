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

  imageAssetContentUrl(agentId: string, sessionId: string, assetId: string, mode: 'published' | 'debug' = 'published') {
    const query = mode === 'debug' ? '?mode=debug' : ''
    return `${api.baseURL}/agents/${encodeURIComponent(agentId)}/sessions/${encodeURIComponent(sessionId)}/assets/${encodeURIComponent(assetId)}/content${query}`
  },

  async loadGeneratedImage(agentId: string, sessionId: string, assetId: string, token: string, mode: 'published' | 'debug' = 'published') {
    const delays = [0, 300, 600, 1200, 2400]
    let lastStatus = 0
    for (const delay of delays) {
      if (delay) await new Promise((resolve) => setTimeout(resolve, delay))
      const response = await fetch(this.imageAssetContentUrl(agentId, sessionId, assetId, mode), {
        headers: { Authorization: `Bearer ${token}` },
      })
      if (response.ok) return URL.createObjectURL(await response.blob())
      lastStatus = response.status
      if (response.status !== 404 && response.status < 500) break
    }
    throw new Error(`图片加载失败（${lastStatus}）`)
  },

  async downloadGeneratedImage(agentId: string, sessionId: string, assetId: string, token: string, mode: 'published' | 'debug' = 'published') {
    const response = await fetch(this.imageAssetContentUrl(agentId, sessionId, assetId, mode), {
      headers: { Authorization: `Bearer ${token}` },
    })
    if (!response.ok) throw new Error(`图片下载失败（${response.status}）`)
    return response.blob()
  },

  async loadImage(agentId: string, sessionId: string, fileId: string, token: string, mode: 'published' | 'debug' = 'published') {
    const response = await fetch(this.imageContentUrl(agentId, sessionId, fileId, mode), {
      headers: { Authorization: `Bearer ${token}` },
    })
    if (!response.ok) throw new Error('图片加载失败')
    return URL.createObjectURL(await response.blob())
  },
}
