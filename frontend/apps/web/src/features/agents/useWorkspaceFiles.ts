import { useCallback, useEffect, useRef, useState } from 'react'

import { workspaceService } from './workspace-service'
import type { WorkspaceFile } from './workspace-service'

interface WorkspaceRequest {
  mode: 'debug' | 'published'
  agentId?: string
  sessionId: string | null
  token: string | null
}

export function useWorkspaceFiles({ mode, agentId, sessionId, token }: WorkspaceRequest) {
  const [files, setFiles] = useState<WorkspaceFile[]>([])
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [selectedPath, setSelectedPath] = useState<string | null>(null)
  const [previewUrl, setPreviewUrl] = useState<string | null>(null)
  const [previewText, setPreviewText] = useState<string | null>(null)
  const previewUrlRef = useRef<string | null>(null)
  const selectedPathRef = useRef<string | null>(null)
  const requestId = useRef(0)
  const previewRequestId = useRef(0)

  const clearPreview = useCallback(() => {
    previewRequestId.current += 1
    if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current)
    previewUrlRef.current = null
    setPreviewUrl(null)
    setPreviewText(null)
  }, [])

  const refresh = useCallback(async () => {
    const id = ++requestId.current
    if (!sessionId || !token || (mode === 'debug' && !agentId)) {
      setFiles([])
      setSelectedPath(null)
      selectedPathRef.current = null
      clearPreview()
      setError(null)
      return
    }
    setIsLoading(true)
    setError(null)
    try {
      const result = mode === 'debug'
        ? await workspaceService.listDebug(agentId!, sessionId, token)
        : await workspaceService.listPublished(sessionId, token)
      if (requestId.current !== id) return
      setFiles(result.files)
      const hasSelectedFile = result.files.some((file) => file.path === selectedPathRef.current)
      if (!hasSelectedFile) clearPreview()
      selectedPathRef.current = hasSelectedFile ? selectedPathRef.current : null
      setSelectedPath(selectedPathRef.current)
    } catch (requestError) {
      if (requestId.current === id) setError(requestError instanceof Error ? requestError.message : '工作区文件加载失败')
    } finally {
      if (requestId.current === id) setIsLoading(false)
    }
  }, [agentId, clearPreview, mode, sessionId, token])

  useEffect(() => {
    setFiles([])
    setSelectedPath(null)
    selectedPathRef.current = null
    clearPreview()
    void refresh()
    return () => {
      requestId.current += 1
      previewRequestId.current += 1
    }
  }, [clearPreview, refresh])

  const select = useCallback(async (file: WorkspaceFile) => {
    if (!sessionId || !token || (mode === 'debug' && !agentId)) return
    setSelectedPath(file.path)
    selectedPathRef.current = file.path
    clearPreview()
    const previewId = previewRequestId.current
    const isHtml = file.media_type === 'text/html'
    const previewable = ['text/plain', 'text/markdown', 'text/csv', 'text/html', 'image/png', 'image/jpeg', 'image/webp'].includes(file.media_type)
    if (file.size > (isHtml ? 5 * 1024 * 1024 : 1024 * 1024) || !previewable) return
    try {
      const blob = mode === 'debug'
        ? await workspaceService.loadDebug(agentId!, sessionId, file.path, token)
        : await workspaceService.loadPublished(sessionId, file.path, token)
      if (previewRequestId.current !== previewId) return
      if (file.media_type.startsWith('image/')) {
        const url = URL.createObjectURL(blob)
        previewUrlRef.current = url
        setPreviewUrl(url)
      } else setPreviewText(await blob.text())
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : '文件预览失败')
    }
  }, [agentId, clearPreview, mode, sessionId, token])

  const download = useCallback(async (file: WorkspaceFile) => {
    if (!sessionId || !token || (mode === 'debug' && !agentId)) return
    try {
      const blob = mode === 'debug'
        ? await workspaceService.downloadDebug(agentId!, sessionId, file.path, token)
        : await workspaceService.downloadPublished(sessionId, file.path, token)
      const url = URL.createObjectURL(blob)
      const anchor = document.createElement('a')
      anchor.href = url
      anchor.download = file.name
      anchor.click()
      window.setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : '文件下载失败')
    }
  }, [agentId, mode, sessionId, token])

  useEffect(() => () => {
    if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current)
  }, [])

  return { files, isLoading, error, selectedPath, previewUrl, previewText, refresh, select, download, closePreview: () => { setSelectedPath(null); selectedPathRef.current = null; clearPreview() } }
}
