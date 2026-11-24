import { ArrowLeft, Bot, CircleAlert, FilePlus2, FileText, Image as ImageIcon, LoaderCircle, Plus, Send, Square, X } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import type { ChangeEvent, FormEvent, KeyboardEvent } from 'react'
import { useNavigate, useParams } from 'react-router-dom'

import { ThemeToggle } from '@/components/layout/ThemeToggle'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { attachmentService } from '@/features/agents/attachment-service'
import { MarkdownContent } from '@/features/agents/components/MarkdownContent'
import { GeneratedImage } from '@/features/agents/components/GeneratedImage'
import { WorkspaceBrowser } from '@/features/agents/components/WorkspaceBrowser'
import { ReasoningMessage } from '@/features/agents/components/ReasoningMessage'
import type { DebugMessage } from '@/features/agents/debug-types'
import { usePublishedSession } from '@/features/agents/usePublishedSession'
import { useWorkspaceFiles } from '@/features/agents/useWorkspaceFiles'
import { agentService } from '@/features/agents/services'
import type { Agent } from '@/features/agents/types'
import { ApiError } from '@/shared/utils/api'
import { useAuthStore } from '@/shared/stores/auth'

function errorMessage(error: unknown) {
  if (error instanceof ApiError && (error.status === 401 || error.status === 403)) return '你没有权限访问这个 Agent'
  if (error instanceof ApiError && error.status === 404) return 'Agent 不存在或不可访问'
  return error instanceof Error ? error.message : 'Agent 信息加载失败，请稍后重试'
}

function PendingAttachment({ item, disabled, onRemove }: { item: { localId: string; file: File; isUploading: boolean; error?: string }; disabled: boolean; onRemove: (localId: string) => void }) {
  const [previewUrl, setPreviewUrl] = useState<string | null>(null)
  const isImage = item.file.type.startsWith('image/')

  useEffect(() => {
    if (!isImage) return
    const url = URL.createObjectURL(item.file)
    setPreviewUrl(url)
    return () => URL.revokeObjectURL(url)
  }, [isImage, item.file])

  if (isImage) {
    return <div className="flex w-28 shrink-0 flex-col gap-1.5 rounded-md border bg-card p-1.5 text-xs">
      <div className="relative">
        {previewUrl && <img alt={`待发送图片：${item.file.name}`} className="h-24 w-full rounded object-cover" src={previewUrl} />}
        <Button type="button" variant="ghost" size="icon" className="absolute right-1 top-1 h-7 w-7 bg-background/90" aria-label={`移除 ${item.file.name}`} disabled={disabled} onClick={() => onRemove(item.localId)}><X className="h-4 w-4" /></Button>
      </div>
      <div className="min-w-0 px-0.5">
        <p className="truncate font-medium" title={item.file.name}>{item.file.name}</p>
        <p className={item.error ? 'text-destructive' : 'text-muted-foreground'}>{item.isUploading ? '上传中…' : item.error ? '上传失败' : `${Math.ceil(item.file.size / 1024)} KB`}</p>
      </div>
    </div>
  }

  return <div className="flex min-w-0 items-center gap-2 rounded-md border bg-card p-1.5 text-xs">
    <FileText className="ml-1 h-5 w-5 shrink-0 text-muted-foreground" />
    <div className="min-w-0 flex-1">
      <p className="max-w-48 truncate font-medium" title={item.file.name}>{item.file.name}</p>
      <p className={item.error ? 'text-destructive' : 'text-muted-foreground'}>{item.isUploading ? '上传中…' : item.error ? '上传失败' : `${Math.ceil(item.file.size / 1024)} KB`}</p>
    </div>
    <Button type="button" variant="ghost" size="icon" className="h-7 w-7 shrink-0" aria-label={`移除 ${item.file.name}`} disabled={disabled} onClick={() => onRemove(item.localId)}><X className="h-4 w-4" /></Button>
  </div>
}

function GeneratedImageBubble({ message, agentId, token }: { message: Extract<DebugMessage, { kind: 'image' }>; agentId?: string; token: string | null }) {
  const [url, setUrl] = useState<string | null>(null)
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    if (!agentId || !token || !message.sessionId) return
    let active = true
    void attachmentService.loadGeneratedImage(agentId, message.sessionId, message.assetId, token).then((nextUrl) => {
      if (active) setUrl(nextUrl)
      else URL.revokeObjectURL(nextUrl)
    }).catch(() => { if (active) setFailed(true) })
    return () => { active = false }
  }, [agentId, message.assetId, message.sessionId, token])
  useEffect(() => () => { if (url) URL.revokeObjectURL(url) }, [url])
  return <div className="ml-11 flex min-w-0 max-w-[80%] flex-col gap-1"><div className="flex items-center gap-1 text-[11px] font-medium text-muted-foreground"><ImageIcon className="h-3.5 w-3.5" />生成图片</div>{url ? <GeneratedImage src={url} filename={message.filename} onDownload={() => attachmentService.downloadGeneratedImage(agentId!, message.sessionId!, message.assetId, token!)} /> : <p className="text-xs text-muted-foreground">{failed ? '图片加载失败' : '图片加载中…'}</p>}</div>
}

function MessageBubble({ message, agentId, token }: { message: DebugMessage; agentId?: string; token: string | null }) {
  const [imageUrls, setImageUrls] = useState<Record<string, string>>({})
  const attachments = message.kind === 'human' && 'attachments' in message ? message.attachments ?? [] : []

  useEffect(() => {
    if (!agentId || !token) return
    let active = true
    const urls: string[] = []
    void Promise.all(attachments.filter((file) => file.mime_type.startsWith('image/')).map(async (file) => {
      try {
        const url = await attachmentService.loadImage(agentId, file.session_id, file.file_id, token)
        urls.push(url)
        if (active) setImageUrls((current) => ({ ...current, [file.file_id]: url }))
        else URL.revokeObjectURL(url)
      } catch {
        if (active) setImageUrls((current) => ({ ...current, [file.file_id]: '' }))
      }
    }))
    return () => { active = false; urls.forEach(URL.revokeObjectURL) }
  }, [agentId, attachments.map((file) => file.file_id).join(','), token])

  if (message.kind === 'human') {
    return <div className="flex justify-end"><div className="max-w-[88%] rounded-lg bg-primary px-4 py-3 text-sm text-primary-foreground"><p className="whitespace-pre-wrap break-words">{message.content}</p>{attachments.length > 0 && <div className="mt-3 flex flex-wrap gap-2">{attachments.map((file) => file.mime_type.startsWith('image/') ? imageUrls[file.file_id] ? <img key={file.file_id} alt={file.filename} className="max-h-56 max-w-full rounded-md object-contain" src={imageUrls[file.file_id]} /> : <span key={file.file_id} className="rounded bg-primary-foreground/15 px-2 py-1 text-xs">图片加载失败：{file.filename}</span> : <span key={file.file_id} className="flex max-w-60 items-center gap-2 rounded-md bg-primary-foreground/15 px-2 py-1 text-xs"><FileText className="h-4 w-4 shrink-0" /><span className="truncate">{file.filename}</span></span>)}</div>}</div></div>
  }
  if (message.kind === 'assistant') {
    return <div className="flex shrink-0 gap-3"><div className="mt-1 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary/10 text-primary"><Bot className="h-4 w-4" /></div><div className="min-w-0 max-w-[80%] overflow-hidden rounded-2xl rounded-tl-md border bg-card px-4 py-3 text-sm [&_pre]:max-w-full [&_pre]:overflow-x-auto [&_pre]:whitespace-pre"><MarkdownContent content={message.content || (message.status === 'streaming' ? '正在生成…' : '')} />{message.finishReason && <p className="mt-2 text-xs text-muted-foreground">{message.finishReason}</p>}</div></div>
  }
  if (message.kind === 'tool-call') {
    const isRunning = message.status === 'streaming' || message.status === 'running'
    const statusLabel = isRunning ? '执行中' : message.status === 'failed' ? '执行失败' : '已完成'
    return <details className="ml-11 rounded-lg border bg-muted/50 px-3 py-2 text-xs"><summary className="flex cursor-pointer list-none items-center gap-2 text-muted-foreground"><span className="flex min-w-0 flex-1 items-center gap-2">{isRunning ? <LoaderCircle className="h-3.5 w-3.5 shrink-0 animate-spin" aria-hidden="true" /> : <span className={`h-2 w-2 shrink-0 rounded-full ${message.status === 'failed' ? 'bg-destructive' : 'bg-emerald-500'}`} aria-hidden="true" />}<span className="truncate">{message.name ? `工具：${message.name}` : '工具调用'}</span></span><span className={message.status === 'failed' ? 'text-destructive' : isRunning ? 'text-amber-600 dark:text-amber-400' : 'text-emerald-600 dark:text-emerald-400'}>{statusLabel}</span></summary><div className="mt-2 space-y-2"><div><p className="font-medium text-muted-foreground">参数</p><pre className="mt-1 max-h-40 overflow-auto whitespace-pre-wrap break-words">{message.argumentsText || '无参数'}</pre></div>{message.result && <div><p className="font-medium text-muted-foreground">结果</p><pre className="mt-1 max-h-40 overflow-auto whitespace-pre-wrap break-words">{message.result}</pre></div>}</div></details>
  }
  if (message.kind === 'tool-result') return null
  if (message.kind === 'image') {
    return <GeneratedImageBubble message={message} agentId={agentId} token={token} />
  }
  if (message.kind === 'reasoning') return <ReasoningMessage id={message.id} content={message.content} className="ml-11 max-w-[80%]" />
  return <div role="status" className="flex items-center gap-2 rounded-lg bg-destructive/10 px-3 py-2 text-sm text-destructive"><CircleAlert className="h-4 w-4" />{message.content}</div>
}

export function ChatPage() {
  const { agentId } = useParams<{ agentId: string }>()
  const navigate = useNavigate()
  const token = useAuthStore((state) => state.accessToken)
  const [agent, setAgent] = useState<Agent | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const session = usePublishedSession(agentId, token)
  const workspace = useWorkspaceFiles({ mode: 'published', sessionId: session.sessionId, token })
  const [activeView, setActiveView] = useState<'conversation' | 'workspace'>('conversation')
  const [isFollowing, setIsFollowing] = useState(true)
  const wasRunning = useRef(false)
  const viewportRef = useRef<HTMLDivElement>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    if (!agentId || !token) return
    let active = true
    void agentService.get(agentId, token).then((value) => {
      if (active) setAgent(value)
    }).catch((error: unknown) => {
      if (active) setLoadError(errorMessage(error))
    })
    return () => { active = false }
  }, [agentId, token])

  useEffect(() => {
    if (wasRunning.current && !session.isRunning) void workspace.refresh()
    wasRunning.current = session.isRunning
  }, [session.isRunning, workspace.refresh])

  function atBottom() {
    const element = viewportRef.current
    return !element || element.scrollHeight - element.scrollTop - element.clientHeight <= 64
  }

  function handleScroll() {
    setIsFollowing(atBottom())
  }

  const messageVersion = session.messages.map((message) => `${message.id}:${message.kind === 'assistant' || message.kind === 'reasoning' ? message.content : message.kind === 'tool-call' ? `${message.argumentsText}:${message.result ?? ''}:${message.status}` : ''}`).join('|')

  useEffect(() => {
    if (!messageVersion || !isFollowing) return
    viewportRef.current?.scrollTo({ top: viewportRef.current.scrollHeight, behavior: 'auto' })
  }, [isFollowing, messageVersion])

  function handleFileSelection(event: ChangeEvent<HTMLInputElement>) {
    const files = Array.from(event.target.files ?? [])
    if (files.length) void session.addAttachments(files)
    event.target.value = ''
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    void session.sendMessage()
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      if (session.input.trim() && !session.isRunning) void session.sendMessage()
    }
  }

  const canSend = Boolean(agentId && token && (session.input.trim() || session.attachments.some((item) => item.metadata)) && session.attachments.every((item) => item.metadata && !item.error && !item.isUploading) && !session.isRunning && !loadError)
  const isLoading = !agent && !loadError

  return <main className="flex h-screen min-h-0 flex-col overflow-hidden bg-background supports-[height:100dvh]:h-dvh"><header className="flex shrink-0 items-center justify-between border-b bg-background/95 px-4 py-3 backdrop-blur sm:px-6"><div className="flex min-w-0 items-center gap-3"><Button type="button" variant="ghost" size="icon" aria-label="返回 Agent 列表" onClick={() => navigate('/agents')}><ArrowLeft /></Button><div className="min-w-0"><h1 className="truncate font-semibold">{agent?.name || 'Agent 对话'}</h1><p className="truncate text-xs text-muted-foreground">{agent ? '已发布版本 · 对话会自动保存' : '正式对话'}</p></div></div><div className="flex shrink-0 items-center gap-2"><ThemeToggle /><Button type="button" variant="outline" size="sm" onClick={session.clear} disabled={session.isRunning}><Plus />新会话</Button></div></header><div className="mx-auto flex w-full max-w-[1200px] shrink-0 justify-end px-4 pt-2 sm:w-[80vw] sm:px-6"><div className="inline-flex items-center rounded-lg bg-muted/40 p-0.5" role="group" aria-label="切换视图"><Button type="button" size="sm" variant="ghost" className={activeView === 'conversation' ? 'border-transparent bg-background/80 font-semibold text-[var(--selected-text)] shadow-sm hover:border-transparent hover:bg-background/80' : 'border-transparent bg-transparent text-muted-foreground shadow-none hover:border-transparent hover:bg-transparent'} aria-pressed={activeView === 'conversation'} onClick={() => setActiveView('conversation')}>对话</Button><Button type="button" size="sm" variant="ghost" className={activeView === 'workspace' ? 'border-transparent bg-background/80 font-semibold text-[var(--selected-text)] shadow-sm hover:border-transparent hover:bg-background/80' : 'border-transparent bg-transparent text-muted-foreground shadow-none hover:border-transparent hover:bg-transparent'} aria-pressed={activeView === 'workspace'} onClick={() => setActiveView('workspace')}>工作区</Button></div></div>{activeView === 'workspace' ? <div className="mx-auto flex min-h-0 w-full max-w-[1200px] flex-1 flex-col overflow-hidden px-4 sm:w-[80vw] sm:px-6"><WorkspaceBrowser files={workspace.files} isLoading={workspace.isLoading} error={workspace.error} selectedPath={workspace.selectedPath} previewUrl={workspace.previewUrl} previewText={workspace.previewText} onRefresh={() => void workspace.refresh()} onSelect={(file) => void workspace.select(file)} onDownload={(file) => void workspace.download(file)} onClosePreview={workspace.closePreview} /></div> : <div ref={viewportRef} onScroll={handleScroll} className="mx-auto flex w-full max-w-[1200px] min-h-0 min-w-0 flex-1 flex-col gap-4 overflow-y-auto overscroll-contain px-4 py-6 sm:w-[80vw] sm:px-6" role="log" aria-live="polite">{isLoading && <div className="flex flex-1 items-center justify-center text-sm text-muted-foreground"><LoaderCircle className="mr-2 h-4 w-4 animate-spin" />正在加载 Agent…</div>}{loadError && <div className="m-auto flex max-w-md flex-col items-center gap-3 text-center"><CircleAlert className="h-8 w-8 text-destructive" /><p role="alert" className="text-sm text-destructive">{loadError}</p><Button type="button" variant="outline" onClick={() => navigate('/agents')}>返回 Agent 列表</Button></div>}{!isLoading && !loadError && !session.messages.length && <div className="m-auto flex max-w-md flex-col items-center gap-3 text-center"><div className="rounded-full bg-primary/10 p-4 text-primary"><Bot className="h-8 w-8" /></div><h2 className="text-xl font-semibold">开始与 {agent?.name || 'Agent'} 对话</h2><p className="text-sm text-muted-foreground">这是已发布版本的正式对话。对话会自动保存，可在刷新后继续。</p></div>}{session.messages.map((message) => <MessageBubble key={message.id} message={message} agentId={agentId} token={token} />)}{session.error && <div role="alert" className="flex items-center gap-2 rounded-lg bg-destructive/10 px-3 py-2 text-sm text-destructive"><CircleAlert className="h-4 w-4" />{session.error}</div>}</div>}{activeView === 'conversation' && <div className="shrink-0 bg-background/95 p-3 backdrop-blur sm:p-4"><div className="mx-auto mb-2 flex w-full max-w-[1200px] flex-wrap gap-2 px-4 sm:w-[80vw] sm:px-6">{session.attachments.map((item) => <PendingAttachment key={item.localId} item={item} disabled={session.isRunning} onRemove={session.removeAttachment} />)}</div><form className="mx-auto flex w-full max-w-[1200px] items-center gap-2 px-4 sm:w-[80vw] sm:px-6" onSubmit={submit}><input ref={fileInputRef} className="sr-only" type="file" multiple accept=".txt,.md,.csv,.png,.jpg,.jpeg,.webp,text/plain,text/markdown,text/csv,image/png,image/jpeg,image/webp" onChange={handleFileSelection} /><Button type="button" variant="outline" size="icon" className="h-10 w-10 shrink-0" aria-label="添加附件" title={`添加附件（最多 5 个，当前 ${session.attachments.length} 个）`} disabled={!agent || Boolean(loadError) || session.isRunning || session.attachments.length >= 5} onClick={() => fileInputRef.current?.click()}><FilePlus2 /></Button><Textarea aria-label="对话消息" className="h-10 min-h-0 resize-none self-center py-2 text-base" placeholder={loadError ? '当前 Agent 不可用' : '输入消息…'} disabled={!agent || Boolean(loadError)} value={session.input} onChange={(event) => session.setInput(event.target.value)} onKeyDown={handleKeyDown} />{session.isRunning ? <Button type="button" variant="outline" size="icon" className="h-10 w-10 shrink-0" aria-label="停止生成" onClick={session.cancel}><Square /></Button> : <Button type="submit" size="icon" className="h-10 w-10 shrink-0" aria-label="发送消息" disabled={!canSend}><Send /></Button>}</form><p className="mx-auto mt-2 max-w-3xl text-center text-[11px] text-muted-foreground">Enter 发送，Shift + Enter 换行</p></div>}</main>
}
