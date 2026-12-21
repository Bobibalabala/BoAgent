import { ArrowDown, Bot, CircleAlert, ChevronDown, ChevronUp, FilePlus2, FileText, Image as ImageIcon, LoaderCircle, RefreshCw, Send, Square, Wrench, X } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import type { ChangeEvent, FormEvent } from 'react'

import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'

import { attachmentService } from '../attachment-service'
import type { DebugMessage } from '../debug-types'
import { useDebugSession } from '../useDebugSession'
import { useWorkspaceFiles } from '../useWorkspaceFiles'
import { MarkdownContent } from './MarkdownContent'
import { GeneratedImage } from './GeneratedImage'
import { ReasoningMessage } from './ReasoningMessage'
import { WorkspaceBrowser } from './WorkspaceBrowser'

interface DebugPanelProps {
  agentId?: string
  token: string | null
  disabled?: boolean
  isDirty?: boolean
}

function messageLabel(message: DebugMessage) {
  if (message.kind === 'human') return '你'
  if (message.kind === 'assistant') return 'Agent'
  if (message.kind === 'reasoning') return '思考过程'
  if (message.kind === 'tool-call') return message.name || '工具'
  if (message.kind === 'tool-result') return message.name || '工具结果'
  return '运行状态'
}

function PendingAttachment({ item, disabled, onRemove }: { item: { localId: string; file: File; isUploading: boolean; error?: string }; disabled: boolean; onRemove: (localId: string) => void }) {
  const [previewUrl, setPreviewUrl] = useState<string | null>(null)
  const isImage = item.file.type.startsWith('image/')

  useEffect(() => {
    if (!isImage) {
      setPreviewUrl(null)
      return
    }
    const url = URL.createObjectURL(item.file)
    setPreviewUrl(url)
    return () => URL.revokeObjectURL(url)
  }, [isImage, item.file])

  if (isImage) {
    return <div className="flex w-28 shrink-0 flex-col gap-1.5 rounded-md border bg-background p-1.5 text-xs">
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

  return <div className="flex min-w-0 items-center gap-2 rounded-md border bg-background px-2 py-1 text-xs"><FileText className="h-3.5 w-3.5 shrink-0" /><span className="max-w-44 truncate" title={item.file.name}>{item.file.name}</span>{item.isUploading ? <LoaderCircle className="h-3.5 w-3.5 animate-spin" aria-label="上传中" /> : item.error ? <span role="alert" className="text-destructive">上传失败</span> : <span className="text-muted-foreground">{Math.ceil(item.file.size / 1024)} KB</span>}<Button type="button" size="icon" variant="ghost" className="h-6 w-6 shrink-0" aria-label={`移除 ${item.file.name}`} disabled={disabled} onClick={() => onRemove(item.localId)}><X className="h-3.5 w-3.5" /></Button></div>
}

function GeneratedImageMessage({ message, agentId, token }: { message: Extract<DebugMessage, { kind: 'image' }>; agentId?: string; token: string | null }) {
  const [url, setUrl] = useState<string | null>(null)
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    if (!agentId || !token || !message.sessionId) return
    let active = true
    void attachmentService.loadGeneratedImage(agentId, message.sessionId, message.assetId, token, 'debug').then((nextUrl) => {
      if (active) setUrl(nextUrl)
      else URL.revokeObjectURL(nextUrl)
    }).catch(() => { if (active) setFailed(true) })
    return () => { active = false }
  }, [agentId, message.assetId, message.sessionId, token])
  useEffect(() => () => { if (url) URL.revokeObjectURL(url) }, [url])
  return <div className="ml-6 min-w-0"><div className="mb-1 flex items-center gap-1 text-[11px] font-medium text-muted-foreground"><ImageIcon className="h-3.5 w-3.5" />生成图片</div>{url ? <GeneratedImage src={url} filename={message.filename} onDownload={() => attachmentService.downloadGeneratedImage(agentId!, message.sessionId!, message.assetId, token!, 'debug')} /> : <p className="text-xs text-muted-foreground">{failed ? '图片加载失败' : '图片加载中…'}</p>}</div>
}

function MessageItem({ message, agentId, token }: { message: DebugMessage; agentId?: string; token: string | null }) {
  const [expanded, setExpanded] = useState(false)
  const [imageUrls, setImageUrls] = useState<Record<string, string>>({})
  const attachments = message.kind === 'human' ? message.attachments ?? [] : []
  useEffect(() => {
    if (!agentId || !token || message.kind !== 'human') return
    let active = true
    const created: string[] = []
    void Promise.all(attachments.filter((item) => item.mime_type.startsWith('image/')).map(async (item) => {
      try {
        const url = await attachmentService.loadImage(agentId, item.session_id, item.file_id, token, 'debug')
        created.push(url)
        if (active) setImageUrls((current) => ({ ...current, [item.file_id]: url }))
        else URL.revokeObjectURL(url)
      } catch {
        if (active) setImageUrls((current) => ({ ...current, [item.file_id]: '' }))
      }
    }))
    return () => { active = false; created.forEach((url) => URL.revokeObjectURL?.(url)) }
  }, [agentId, attachments.map((item) => item.file_id).join(','), message.kind, token])
  if (message.kind === 'human') {
    return <div className="flex justify-end"><div className="max-w-[88%] rounded-lg bg-primary px-3 py-2 text-sm text-primary-foreground"><div className="mb-1 text-[11px] font-medium opacity-80">{messageLabel(message)}</div>{message.content && <p className="whitespace-pre-wrap break-words">{message.content}</p>}{attachments.length > 0 && <div className="mt-2 flex flex-wrap gap-2">{attachments.map((item) => item.mime_type.startsWith('image/') ? imageUrls[item.file_id] ? <img key={item.file_id} alt={item.filename} className="max-h-48 max-w-full rounded object-contain" src={imageUrls[item.file_id]} /> : <span key={item.file_id} role="status" className="text-xs">图片加载中：{item.filename}</span> : <span key={item.file_id} className="flex max-w-52 items-center gap-1 rounded bg-primary-foreground/15 px-2 py-1 text-xs"><FileText className="h-3.5 w-3.5" /><span className="truncate">{item.filename}</span></span>)}</div>}</div></div>
  }
  if (message.kind === 'assistant') {
    if (!message.content) return null
    return <div className="flex min-w-0 items-start gap-2"><div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-muted"><Bot className="h-4 w-4" /></div><div className="min-w-0 flex-1 rounded-lg border bg-card px-3 py-2 text-sm"><div className="mb-1 text-[11px] font-medium text-muted-foreground">{messageLabel(message)}</div><MarkdownContent content={message.content} />{message.finishReason && message.finishReason !== 'stop' && <p className="mt-2 text-[11px] text-muted-foreground">结束原因：{message.finishReason}</p>}</div></div>
  }
  if (message.kind === 'reasoning') return <ReasoningMessage id={message.id} content={message.content} className="ml-6" />
  if (message.kind === 'image') {
    return <GeneratedImageMessage message={message} agentId={agentId} token={token} />
  }
  if (message.kind === 'tool-call') {
    const contentId = `tool-details-${message.id.replace(/[^a-zA-Z0-9_-]/g, '-')}`
    const isRunning = message.status === 'streaming' || message.status === 'running'
    return <div className="ml-6 rounded-lg border border-amber-300/60 bg-amber-50/60 px-3 py-2 text-sm dark:bg-amber-950/20"><div className="flex min-h-8 items-center gap-2 text-xs font-medium"><Wrench className="h-4 w-4 shrink-0" aria-hidden="true" /><span className="min-w-0 truncate">{messageLabel(message)}</span>{isRunning ? <span className="ml-auto" role="status" aria-label={`${messageLabel(message)}运行中`}><LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" /></span> : <button type="button" className="ml-auto inline-flex h-8 w-8 items-center justify-center rounded-md text-muted-foreground transition-colors hover:bg-amber-100 hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring dark:hover:bg-amber-900/40" aria-expanded={expanded} aria-controls={contentId} aria-label={`${expanded ? '收起' : '展开'}${messageLabel(message)}详情`} onClick={() => setExpanded((value) => !value)}>{expanded ? <ChevronUp className="h-4 w-4" aria-hidden="true" /> : <ChevronDown className="h-4 w-4" aria-hidden="true" />}</button>}</div>{!isRunning && expanded && <div id={contentId} className="mt-2 space-y-2 border-t border-amber-300/40 pt-2 text-xs"><div><p className="mb-1 font-medium text-muted-foreground">参数</p><pre className="max-h-40 max-w-full overflow-auto whitespace-pre-wrap break-words rounded bg-background/70 p-2">{message.argumentsText || '无参数'}</pre></div><div><p className="mb-1 font-medium text-muted-foreground">结果</p><pre className="max-h-40 max-w-full overflow-auto whitespace-pre-wrap break-words rounded bg-background/70 p-2">{message.result || '无结果'}</pre></div></div>}</div>
  }
  if (message.kind === 'tool-result') return null
  return <div className={`flex items-center gap-2 rounded-md px-3 py-2 text-sm ${message.status === 'failed' || message.status === 'error' ? 'bg-destructive/10 text-destructive' : 'bg-muted text-muted-foreground'}`}><CircleAlert className="h-4 w-4" />{message.content}</div>
}

export function DebugPanel({ agentId, token, disabled = false, isDirty = false }: DebugPanelProps) {
  const session = useDebugSession(agentId, token, !disabled)
  const viewportRef = useRef<HTMLDivElement>(null)
  const [isFollowing, setIsFollowing] = useState(true)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const workspace = useWorkspaceFiles({ mode: 'debug', agentId, sessionId: session.sessionId, token })
  const [activeView, setActiveView] = useState<'conversation' | 'workspace'>('conversation')
  const wasRunning = useRef(false)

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
  let lastHumanMessageIndex = -1
  session.messages.forEach((message, index) => { if (message.kind === 'human') lastHumanMessageIndex = index })
  const hasOutput = session.messages.slice(lastHumanMessageIndex + 1).some((message) => (message.kind === 'assistant' || message.kind === 'reasoning' || message.kind === 'tool-call') && Boolean(message.kind === 'tool-call' ? (message.argumentsText || message.result) : message.content))
  const isWaitingForOutput = session.isRunning && !hasOutput

  useEffect(() => {
    if (!messageVersion) return
    if (isFollowing && viewportRef.current) viewportRef.current.scrollTo({ top: viewportRef.current.scrollHeight, behavior: 'auto' })
  }, [isFollowing, messageVersion])

  function jumpToLatest() {
    viewportRef.current?.scrollTo({ top: viewportRef.current.scrollHeight, behavior: 'smooth' })
    setIsFollowing(true)
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    void session.sendMessage()
  }

  function handleFileSelection(event: ChangeEvent<HTMLInputElement>) {
    const files = Array.from(event.target.files ?? [])
    if (files.length) void session.addAttachments(files)
    event.target.value = ''
  }

  const canSend = !disabled && Boolean(agentId) && Boolean(token)
    && (Boolean(session.input.trim()) || session.attachments.length > 0)
    && session.attachments.every((item) => item.metadata && !item.error && !item.isUploading)
    && !session.isRunning
  return (
    <section className="flex h-full min-h-0 min-w-0 flex-col overflow-hidden rounded-lg border bg-card" aria-label="Agent 调试">
      <header className="flex shrink-0 items-start justify-between gap-3 border-b px-4 py-3">
        <div>
          <div className="flex items-center gap-2"><Bot className="h-4 w-4 text-primary" /><h2 className="font-semibold">调试</h2></div>
          <p className="mt-1 text-xs text-muted-foreground">{disabled ? '保存 Agent 后才能开始调试' : isDirty ? '使用最近保存的配置，未保存更改不会参与调试' : '使用当前已保存的 draft 配置'}</p>
        </div>
        <div className="flex items-center gap-2">
          <div className="inline-flex items-center rounded-lg bg-muted/40 p-0.5" role="group" aria-label="切换视图">
            <Button type="button" size="sm" variant="ghost" className={activeView === 'conversation' ? 'border-transparent bg-background/80 font-semibold text-[var(--selected-text)] shadow-sm hover:border-transparent hover:bg-background/80' : 'border-transparent bg-transparent text-muted-foreground shadow-none hover:border-transparent hover:bg-transparent'} aria-pressed={activeView === 'conversation'} onClick={() => setActiveView('conversation')}>对话</Button>
            <Button type="button" size="sm" variant="ghost" className={activeView === 'workspace' ? 'border-transparent bg-background/80 font-semibold text-[var(--selected-text)] shadow-sm hover:border-transparent hover:bg-background/80' : 'border-transparent bg-transparent text-muted-foreground shadow-none hover:border-transparent hover:bg-transparent'} aria-pressed={activeView === 'workspace'} onClick={() => setActiveView('workspace')}>工作区</Button>
          </div>
          {session.sessionId && <><span className="max-w-32 truncate rounded bg-muted px-2 py-1 text-[10px] text-muted-foreground" title={session.sessionId}>会话已建立</span><Button type="button" size="icon" variant="ghost" aria-label="开启新会话" title="开启新会话" disabled={session.isRunning} onClick={session.clear}><RefreshCw className="h-4 w-4" /></Button></>}
        </div>
      </header>
      {activeView === 'workspace' ? (
        session.sessionId ? (
          <WorkspaceBrowser files={workspace.files} isLoading={workspace.isLoading} error={workspace.error} selectedPath={workspace.selectedPath} previewUrl={workspace.previewUrl} previewText={workspace.previewText} onRefresh={() => void workspace.refresh()} onSelect={(file) => void workspace.select(file)} onDownload={(file) => void workspace.download(file)} onClosePreview={workspace.closePreview} />
        ) : <div className="flex min-h-0 flex-1 items-center justify-center text-sm text-muted-foreground">建立调试会话后可查看工作区文件</div>
      ) : (
        <div ref={viewportRef} onScroll={handleScroll} className="relative min-h-0 min-w-0 flex-1 space-y-3 overflow-y-auto overflow-x-hidden px-4 py-4" role="log" aria-live="polite">
          {!session.messages.length && !isWaitingForOutput && <div className="flex h-full min-h-72 flex-col items-center justify-center text-center text-sm text-muted-foreground"><Bot className="mb-3 h-8 w-8 opacity-40" /><p>{disabled ? '请先保存 Agent' : '输入一条消息开始调试'}</p></div>}
          {session.messages.map((message) => <MessageItem key={message.id} message={message} agentId={agentId} token={token} />)}
          {isWaitingForOutput && <div className="flex items-center gap-2 rounded-md px-2 py-1 text-xs text-muted-foreground" role="status" aria-label="正在等待 Agent 响应"><LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" />正在等待 Agent 响应…</div>}
          {!isFollowing && session.messages.length > 0 && <Button type="button" size="icon" variant="secondary" aria-label="跳到最新消息" title="跳到最新消息" className="sticky bottom-2 left-1/2 z-10 -translate-x-1/2 rounded-full shadow" onClick={jumpToLatest}><ArrowDown /></Button>}
        </div>
      )}
      {activeView === 'conversation' && session.usage && <div className="flex shrink-0 items-center gap-3 border-t px-4 py-2 text-[11px] text-muted-foreground"><span>Token</span><span>输入 {session.usage.input_tokens ?? '-'}</span><span>输出 {session.usage.output_tokens ?? '-'}</span><span>总计 {session.usage.total_tokens ?? '-'}</span></div>}
      {activeView === 'conversation' && session.error && <div role="alert" className="flex shrink-0 items-center gap-2 border-t bg-destructive/10 px-4 py-2 text-xs text-destructive"><CircleAlert className="h-4 w-4" />{session.error}</div>}
      {activeView === 'conversation' && <div className="shrink-0 border-t p-3">
        <div className="mb-2 flex flex-wrap gap-2">{session.attachments.map((item) => <PendingAttachment key={item.localId} item={item} disabled={session.isRunning} onRemove={session.removeAttachment} />)}</div>
        <form className="flex shrink-0 items-center gap-2" onSubmit={submit}>
          <input ref={fileInputRef} className="sr-only" type="file" multiple accept=".txt,.md,.csv,.png,.jpg,.jpeg,.webp,text/plain,text/markdown,text/csv,image/png,image/jpeg,image/webp" onChange={handleFileSelection} />
          <Button type="button" size="icon" variant="outline" className="h-11 w-11 shrink-0" aria-label="添加调试附件" title={`添加附件（最多 5 个，当前 ${session.attachments.length} 个）`} disabled={disabled || !agentId || !token || session.isRunning || session.attachments.length >= 5} onClick={() => fileInputRef.current?.click()}><FilePlus2 /></Button>
          <Textarea aria-label="调试消息" className="min-h-11 resize-none" disabled={disabled || !agentId || !token} placeholder={disabled ? '保存 Agent 后开始调试' : '输入调试消息…'} value={session.input} onChange={(event) => session.setInput(event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); if (canSend) void session.sendMessage() } }} />
          {session.isRunning ? <Button type="button" variant="outline" size="icon" className="h-11 w-11 shrink-0" aria-label="停止调试" title="停止调试" onClick={session.cancel}><Square /></Button> : <Button type="submit" size="icon" className="h-11 w-11 shrink-0" aria-label="发送调试消息" title="发送调试消息" disabled={!canSend}><Send /></Button>}
        </form>
      </div>}
    </section>
  )
}
