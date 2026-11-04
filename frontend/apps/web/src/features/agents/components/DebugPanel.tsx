import { ArrowDown, Bot, Brain, ChevronDown, ChevronRight, ChevronUp, CircleAlert, LoaderCircle, RefreshCw, Send, Square, Wrench } from 'lucide-react'
import type { FormEvent } from 'react'
import { useEffect, useRef, useState } from 'react'

import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'

import { useDebugSession } from '../useDebugSession'
import type { DebugMessage } from '../debug-types'
import { MarkdownContent } from './MarkdownContent'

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

function reasoningContentId(messageId: string) {
  return `reasoning-content-${messageId.replace(/[^a-zA-Z0-9_-]/g, '-')}`
}

function MessageItem({ message }: { message: DebugMessage }) {
  const [expanded, setExpanded] = useState(message.kind === 'reasoning' && !message.collapsed)
  if (message.kind === 'human') {
    return <div className="flex justify-end"><div className="max-w-[88%] rounded-lg bg-primary px-3 py-2 text-sm text-primary-foreground"><div className="mb-1 text-[11px] font-medium opacity-80">{messageLabel(message)}</div><p className="whitespace-pre-wrap break-words">{message.content}</p></div></div>
  }
  if (message.kind === 'assistant') {
    if (!message.content) return null
    return <div className="flex min-w-0 items-start gap-2"><div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-muted"><Bot className="h-4 w-4" /></div><div className="min-w-0 flex-1 rounded-lg border bg-card px-3 py-2 text-sm"><div className="mb-1 text-[11px] font-medium text-muted-foreground">{messageLabel(message)}</div><MarkdownContent content={message.content} />{message.finishReason && message.finishReason !== 'stop' && <p className="mt-2 text-[11px] text-muted-foreground">结束原因：{message.finishReason}</p>}</div></div>
  }
  if (message.kind === 'reasoning') {
    const contentId = reasoningContentId(message.id)
    return <div className="ml-6 rounded-lg border border-dashed bg-muted/40 px-3 py-2 text-sm"><button type="button" className="flex min-h-8 w-full items-center gap-2 text-left text-xs font-medium text-muted-foreground" aria-expanded={expanded} aria-controls={contentId} onClick={() => setExpanded((value) => !value)}>{expanded ? <ChevronDown className="h-4 w-4" aria-hidden="true" /> : <ChevronRight className="h-4 w-4" aria-hidden="true" />}<Brain className="h-4 w-4" aria-hidden="true" />{messageLabel(message)}<span className="ml-auto">{expanded ? '收起' : '展开'}</span></button>{expanded && <div id={contentId} className="mt-2 text-xs text-muted-foreground"><MarkdownContent content={message.content} /></div>}</div>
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

  const canSend = !disabled && Boolean(agentId) && Boolean(token) && Boolean(session.input.trim()) && !session.isRunning
  return <section className="flex h-full min-h-0 min-w-0 flex-col overflow-hidden rounded-lg border bg-card" aria-label="Agent 调试"><header className="flex shrink-0 items-start justify-between gap-3 border-b px-4 py-3"><div><div className="flex items-center gap-2"><Bot className="h-4 w-4 text-primary" /><h2 className="font-semibold">调试</h2></div><p className="mt-1 text-xs text-muted-foreground">{disabled ? '保存 Agent 后才能开始调试' : isDirty ? '使用最近保存的配置，未保存更改不会参与调试' : '使用当前已保存的 draft 配置'}</p></div><div className="flex items-center gap-2">{session.sessionId && <><span className="max-w-32 truncate rounded bg-muted px-2 py-1 text-[10px] text-muted-foreground" title={session.sessionId}>会话已建立</span><Button type="button" size="icon" variant="ghost" aria-label="开启新会话" title="开启新会话" disabled={session.isRunning} onClick={session.clear}><RefreshCw className="h-4 w-4" /></Button></>}</div></header><div ref={viewportRef} onScroll={handleScroll} className="relative min-h-0 min-w-0 flex-1 space-y-3 overflow-y-auto overflow-x-hidden px-4 py-4" role="log" aria-live="polite">{!session.messages.length && !isWaitingForOutput && <div className="flex h-full min-h-72 flex-col items-center justify-center text-center text-sm text-muted-foreground"><Bot className="mb-3 h-8 w-8 opacity-40" /><p>{disabled ? '请先保存 Agent' : '输入一条消息开始调试'}</p></div>}{session.messages.map((message) => <MessageItem key={message.id} message={message} />)}{isWaitingForOutput && <div className="flex items-center gap-2 rounded-md px-2 py-1 text-xs text-muted-foreground" role="status" aria-label="正在等待 Agent 响应"><LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" />正在等待 Agent 响应…</div>}{!isFollowing && session.messages.length > 0 && <Button type="button" size="icon" variant="secondary" aria-label="跳到最新消息" title="跳到最新消息" className="sticky bottom-2 left-1/2 z-10 -translate-x-1/2 rounded-full shadow" onClick={jumpToLatest}><ArrowDown /></Button>}</div>{session.usage && <div className="flex shrink-0 items-center gap-3 border-t px-4 py-2 text-[11px] text-muted-foreground"><span>Token</span><span>输入 {session.usage.input_tokens ?? '-'}</span><span>输出 {session.usage.output_tokens ?? '-'}</span><span>总计 {session.usage.total_tokens ?? '-'}</span></div>}{session.error && <div role="alert" className="flex shrink-0 items-center gap-2 border-t bg-destructive/10 px-4 py-2 text-xs text-destructive"><CircleAlert className="h-4 w-4" />{session.error}</div>}<form className="flex shrink-0 items-end gap-2 border-t p-3" onSubmit={submit}><Textarea aria-label="调试消息" className="min-h-10 resize-none" disabled={disabled || !agentId || !token} placeholder={disabled ? '保存 Agent 后开始调试' : '输入调试消息…'} value={session.input} onChange={(event) => session.setInput(event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); if (canSend) void session.sendMessage() } }} />{session.isRunning ? <Button type="button" variant="outline" size="icon" aria-label="停止调试" title="停止调试" onClick={session.cancel}><Square /></Button> : <Button type="submit" size="icon" aria-label="发送调试消息" title="发送调试消息" disabled={!canSend}><Send /></Button>}</form></section>
}
