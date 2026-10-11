import { ArrowLeft, Bot, CircleAlert, LoaderCircle, Plus, Send, Square } from 'lucide-react'
import type { FormEvent, KeyboardEvent } from 'react'
import { useEffect, useRef, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'

import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { MarkdownContent } from '@/features/agents/components/MarkdownContent'
import type { DebugMessage } from '@/features/agents/debug-types'
import { usePublishedSession } from '@/features/agents/usePublishedSession'
import { agentService } from '@/features/agents/services'
import type { Agent } from '@/features/agents/types'
import { ApiError } from '@/shared/utils/api'
import { useAuthStore } from '@/shared/stores/auth'

function errorMessage(error: unknown) {
  if (error instanceof ApiError && (error.status === 401 || error.status === 403)) return '你没有权限访问这个 Agent'
  if (error instanceof ApiError && error.status === 404) return 'Agent 不存在或不可访问'
  return error instanceof Error ? error.message : 'Agent 信息加载失败，请稍后重试'
}

function MessageBubble({ message }: { message: DebugMessage }) {
  if (message.kind === 'human') {
    return <div className="flex justify-end"><div className="max-w-[88%] rounded-2xl rounded-br-md bg-primary px-4 py-3 text-sm text-primary-foreground"><p className="whitespace-pre-wrap break-words">{message.content}</p></div></div>
  }
  if (message.kind === 'assistant') {
    return <div className="flex gap-3"><div className="mt-1 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary/10 text-primary"><Bot className="h-4 w-4" /></div><div className="min-w-0 max-w-[88%] rounded-2xl rounded-tl-md border bg-card px-4 py-3 text-sm"><MarkdownContent content={message.content || (message.status === 'streaming' ? '正在生成…' : '')} />{message.finishReason && <p className="mt-2 text-xs text-muted-foreground">{message.finishReason}</p>}</div></div>
  }
  if (message.kind === 'tool-call') {
    return <details className="ml-11 rounded-lg border bg-muted/50 px-3 py-2 text-xs"><summary className="cursor-pointer text-muted-foreground">{message.name ? `工具：${message.name}` : '工具调用'}</summary><div className="mt-2 space-y-2"><div><p className="font-medium text-muted-foreground">参数</p><pre className="mt-1 max-h-40 overflow-auto whitespace-pre-wrap break-words">{message.argumentsText || '无参数'}</pre></div>{message.result && <div><p className="font-medium text-muted-foreground">结果</p><pre className="mt-1 max-h-40 overflow-auto whitespace-pre-wrap break-words">{message.result}</pre></div>}</div></details>
  }
  if (message.kind === 'tool-result') return null
  if (message.kind === 'reasoning') return null
  return <div role="status" className="flex items-center gap-2 rounded-lg bg-destructive/10 px-3 py-2 text-sm text-destructive"><CircleAlert className="h-4 w-4" />{message.content}</div>
}

export function ChatPage() {
  const { agentId } = useParams<{ agentId: string }>()
  const navigate = useNavigate()
  const token = useAuthStore((state) => state.accessToken)
  const [agent, setAgent] = useState<Agent | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const session = usePublishedSession(agentId, token)
  const viewportRef = useRef<HTMLDivElement>(null)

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
    viewportRef.current?.scrollTo({ top: viewportRef.current.scrollHeight, behavior: 'auto' })
  }, [session.messages.length, session.messages.map((message) => message.kind === 'assistant' ? message.content : '').join('')])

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

  const canSend = Boolean(agentId && token && session.input.trim() && !session.isRunning && !loadError)
  const isLoading = !agent && !loadError

  return <main className="flex min-h-screen flex-col bg-background"><header className="flex shrink-0 items-center justify-between border-b bg-background/95 px-4 py-3 backdrop-blur sm:px-6"><div className="flex min-w-0 items-center gap-3"><Button type="button" variant="ghost" size="icon" aria-label="返回 Agent 列表" onClick={() => navigate('/agents')}><ArrowLeft /></Button><div className="min-w-0"><h1 className="truncate font-semibold">{agent?.name || 'Agent 对话'}</h1><p className="truncate text-xs text-muted-foreground">{agent ? '已发布版本 · 对话会自动保存' : '正式对话'}</p></div></div><Button type="button" variant="outline" size="sm" onClick={session.clear} disabled={session.isRunning}><Plus />新会话</Button></header><div ref={viewportRef} className="mx-auto flex w-full max-w-3xl min-h-0 flex-1 flex-col gap-4 overflow-y-auto px-4 py-6 sm:px-6" role="log" aria-live="polite">{isLoading && <div className="flex flex-1 items-center justify-center text-sm text-muted-foreground"><LoaderCircle className="mr-2 h-4 w-4 animate-spin" />正在加载 Agent…</div>}{loadError && <div className="m-auto flex max-w-md flex-col items-center gap-3 text-center"><CircleAlert className="h-8 w-8 text-destructive" /><p role="alert" className="text-sm text-destructive">{loadError}</p><Button type="button" variant="outline" onClick={() => navigate('/agents')}>返回 Agent 列表</Button></div>}{!isLoading && !loadError && !session.messages.length && <div className="m-auto flex max-w-md flex-col items-center gap-3 text-center"><div className="rounded-full bg-primary/10 p-4 text-primary"><Bot className="h-8 w-8" /></div><h2 className="text-xl font-semibold">开始与 {agent?.name || 'Agent'} 对话</h2><p className="text-sm text-muted-foreground">这是已发布版本的正式对话。对话会自动保存，可在刷新后继续。</p></div>}{session.messages.map((message) => <MessageBubble key={message.id} message={message} />)}{session.error && <div role="alert" className="flex items-center gap-2 rounded-lg bg-destructive/10 px-3 py-2 text-sm text-destructive"><CircleAlert className="h-4 w-4" />{session.error}</div>}</div><div className="bg-background/95 p-3 backdrop-blur sm:p-4"><form className="mx-auto flex w-full max-w-3xl items-end gap-2" onSubmit={submit}><Textarea aria-label="对话消息" className="min-h-11 resize-none text-base" placeholder={loadError ? '当前 Agent 不可用' : '输入消息…'} disabled={!agent || Boolean(loadError)} value={session.input} onChange={(event) => session.setInput(event.target.value)} onKeyDown={handleKeyDown} />{session.isRunning ? <Button type="button" variant="outline" size="icon" className="h-11 w-11 shrink-0" aria-label="停止生成" onClick={session.cancel}><Square /></Button> : <Button type="submit" size="icon" className="h-11 w-11 shrink-0" aria-label="发送消息" disabled={!canSend}><Send /></Button>}</form><p className="mx-auto mt-2 max-w-3xl text-center text-[11px] text-muted-foreground">Enter 发送，Shift + Enter 换行</p></div></main>
}
