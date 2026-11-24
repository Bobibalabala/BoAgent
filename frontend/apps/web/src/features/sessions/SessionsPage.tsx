import { ArrowLeft, Bot, CalendarDays, ChevronLeft, ChevronRight, FileText, Search } from 'lucide-react'
import { useEffect, useMemo, useRef, useState } from 'react'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { MarkdownContent } from '@/features/agents/components/MarkdownContent'
import { GeneratedImage } from '@/features/agents/components/GeneratedImage'
import { attachmentService } from '@/features/agents/attachment-service'
import { useWorkspaceFiles } from '@/features/agents/useWorkspaceFiles'
import { WorkspaceBrowser } from '@/features/agents/components/WorkspaceBrowser'
import { useAuthStore } from '@/shared/stores/auth'

import { sessionService } from './services'
import type { AgentFilterOption, SessionDetail, SessionListItem, SessionListParams, ToolCallRecord, TurnRecord } from './types'

const PAGE_SIZE = 20
const TURN_PAGE_SIZE = 50

function localDateStart(value: string) {
  if (!value) return undefined
  const [year, month, day] = value.split('-').map(Number)
  return new Date(year, month - 1, day).getTime()
}

function localDateEnd(value: string) {
  if (!value) return undefined
  const [year, month, day] = value.split('-').map(Number)
  return new Date(year, month - 1, day + 1).getTime() - 1
}

function formatTime(timestamp: number | null) {
  if (timestamp === null) return '—'
  return new Intl.DateTimeFormat('zh-CN', { dateStyle: 'medium', timeStyle: 'short' }).format(timestamp)
}

function textFromBlocks(blocks: unknown) {
  if (!Array.isArray(blocks)) return ''
  return blocks.flatMap((block: unknown) => {
    if (!block || typeof block !== 'object') return []
    const value = block as { type?: unknown; text?: unknown }
    return value.type === 'text' && typeof value.text === 'string' ? [value.text] : []
  }).join('\n')
}

function imageBlocksFromToolCalls(toolCalls: ToolCallRecord[]) {
  return toolCalls.flatMap((call) => {
    let value = call.result
    if (typeof value === 'string') {
      try { value = JSON.parse(value) } catch { return [] }
    }
    const values = Array.isArray(value) ? value : [value]
    return values.filter((item): item is { type: 'image'; asset_id: string; filename?: string; mime_type?: string } => (
      Boolean(item)
      && typeof item === 'object'
      && (item as { type?: unknown }).type === 'image'
      && typeof (item as { asset_id?: unknown }).asset_id === 'string'
    ))
  })
}

function jsonText(value: unknown) {
  if (typeof value === 'string') return value
  if (value === undefined || value === null) return '无'
  return JSON.stringify(value, null, 2)
}

function ToolCall({ call }: { call: ToolCallRecord }) {
  return <details className="rounded-md border bg-muted/30 px-3 py-2"><summary className="cursor-pointer text-sm font-medium">{call.name || '工具调用'} · {call.status || '未知状态'}</summary><div className="mt-3 grid gap-3 text-xs sm:grid-cols-2"><div><p className="mb-1 font-medium text-muted-foreground">参数</p><pre className="max-h-48 overflow-auto whitespace-pre-wrap break-words rounded bg-muted p-2">{jsonText(call.arguments)}</pre></div><div><p className="mb-1 font-medium text-muted-foreground">结果</p><pre className="max-h-48 overflow-auto whitespace-pre-wrap break-words rounded bg-muted p-2">{jsonText(call.result)}</pre></div></div>{call.duration_ms !== undefined && <p className="mt-2 text-xs text-muted-foreground">耗时 {call.duration_ms} ms</p>}</details>
}

function TurnItem({ turn, agentId, sessionId, token }: { turn: TurnRecord; agentId: string; sessionId: string; token: string }) {
  const toolCalls = turn.answer?.tool_calls ?? []
  const query = textFromBlocks(turn.query.blocks)
  const answer = textFromBlocks(turn.answer?.blocks)
  const [imageUrls, setImageUrls] = useState<Record<string, string>>({})
  const attachments = turn.attachments ?? []
  const assets = turn.assets ?? []
  const imageBlocks = [
    ...(turn.answer?.blocks ?? []).filter((block) => block.type === 'image' && typeof block.asset_id === 'string'),
    ...imageBlocksFromToolCalls(toolCalls),
  ].filter((block, index, blocks) => blocks.findIndex((item) => item.asset_id === block.asset_id) === index)
  const allImageKeys = [...attachments.filter((item) => item.mime_type.startsWith('image/')).map((item) => `file:${item.file_id}`), ...assets.map((item) => `asset:${item.asset_id}`)]
  useEffect(() => {
    let active = true
    const urls: string[] = []
    void Promise.all([
      ...attachments.filter((item) => item.mime_type.startsWith('image/')).map(async (item) => {
        try {
          const url = await attachmentService.loadImage(agentId, sessionId, item.file_id, token)
          urls.push(url)
          if (active) setImageUrls((current) => ({ ...current, [`file:${item.file_id}`]: url }))
          else URL.revokeObjectURL(url)
        } catch {
          if (active) setImageUrls((current) => ({ ...current, [`file:${item.file_id}`]: '' }))
        }
      }),
      ...assets.map(async (item) => {
        try {
          const url = await attachmentService.loadGeneratedImage(agentId, sessionId, item.asset_id, token)
          urls.push(url)
          if (active) setImageUrls((current) => ({ ...current, [`asset:${item.asset_id}`]: url }))
          else URL.revokeObjectURL(url)
        } catch {
          if (active) setImageUrls((current) => ({ ...current, [`asset:${item.asset_id}`]: '' }))
        }
      }),
    ])
    return () => { active = false; urls.forEach((url) => URL.revokeObjectURL?.(url)) }
  }, [agentId, allImageKeys.join(','), sessionId, token])
  return <article className="border-b py-5 last:border-b-0"><div className="mb-4 flex items-center justify-between gap-2"><h3 className="flex min-w-0 items-center gap-2 truncate whitespace-nowrap text-xs font-medium text-muted-foreground"><span className="shrink-0">第 {turn.turn_index} 轮 · {formatTime(turn.started_at)}</span><span aria-hidden="true">·</span><span className="truncate font-mono text-[11px]" title={turn.turn_id}>Turn ID: {turn.turn_id}</span></h3><span className="shrink-0 rounded-md border px-2 py-1 text-xs text-muted-foreground">{turn.status}</span></div><div className="space-y-4"><div className="flex justify-end"><div className="max-w-[88%] rounded-lg bg-primary px-4 py-3 text-sm text-primary-foreground">{query ? <p className="whitespace-pre-wrap break-words">{query}</p> : <p className="text-xs opacity-80">附件消息</p>}{attachments.length > 0 && <div className="mt-3 flex flex-wrap gap-2">{attachments.map((item) => { const key = `file:${item.file_id}`; return item.mime_type.startsWith('image/') ? imageUrls[key] ? <img key={key} alt={item.filename} className="max-h-56 max-w-full rounded-md object-contain" src={imageUrls[key]} /> : <span key={key} role="status" className="rounded bg-primary-foreground/15 px-2 py-1 text-xs">图片加载中或不可用：{item.filename}</span> : <span key={key} className="flex max-w-56 items-center gap-2 rounded-md bg-primary-foreground/15 px-2 py-1 text-xs"><FileText className="h-4 w-4 shrink-0" /><span className="truncate">{item.filename}</span></span> })}</div>}</div></div><div className="flex items-start gap-3"><div className="mt-1 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary/10 text-primary"><Bot className="h-4 w-4" /></div><div className="min-w-0 max-w-[88%] rounded-lg border bg-card px-4 py-3 text-sm">{answer ? <MarkdownContent content={answer} /> : <p className="text-muted-foreground">暂无回答</p>}{imageBlocks.map((block) => { const asset = assets.find((item) => item.asset_id === block.asset_id); const key = `asset:${String(block.asset_id)}`; const filename = String(block.filename ?? asset?.filename ?? '生成图片'); return <div key={key} className="mt-3">{imageUrls[key] ? <GeneratedImage src={imageUrls[key]} filename={filename} onDownload={() => attachmentService.downloadGeneratedImage(agentId, sessionId, String(block.asset_id), token)} /> : <span role="status" className="text-xs text-muted-foreground">图片加载中或不可用：{filename}</span>}</div> })}{toolCalls.length > 0 && <section className="mt-3 space-y-2"><h4 className="text-xs font-medium text-muted-foreground">工具调用（{toolCalls.length}）</h4>{toolCalls.map((call, index) => <ToolCall key={call.call_id || `${turn.turn_id}:${index}`} call={call} />)}</section>}{turn.error_message && <p role="status" className="mt-3 rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive">{turn.error_message}</p>}</div></div></div></article>
}

export function SessionsPage() {
  const token = useAuthStore((state) => state.accessToken)
  const [items, setItems] = useState<SessionListItem[]>([])
  const [total, setTotal] = useState(0)
  const [agents, setAgents] = useState<AgentFilterOption[]>([])
  const [selected, setSelected] = useState<SessionDetail | null>(null)
  const workspace = useWorkspaceFiles({ mode: 'published', sessionId: selected?.session_id ?? null, token })
  const [detailView, setDetailView] = useState<'conversation' | 'workspace'>('conversation')
  const [agentId, setAgentId] = useState('')
  const [fromDate, setFromDate] = useState('')
  const [toDate, setToDate] = useState('')
  const [appliedFilters, setAppliedFilters] = useState({ agentId: '', fromDate: '', toDate: '' })
  const [page, setPage] = useState(1)
  const [reloadKey, setReloadKey] = useState(0)
  const [isLoading, setIsLoading] = useState(true)
  const [isLoadingAgents, setIsLoadingAgents] = useState(true)
  const [isLoadingDetail, setIsLoadingDetail] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [agentError, setAgentError] = useState<string | null>(null)
  const [detailError, setDetailError] = useState<string | null>(null)
  const [filterError, setFilterError] = useState<string | null>(null)
  const detailRequestId = useRef(0)
  const pageCount = Math.max(1, Math.ceil(total / PAGE_SIZE))
  const filters = useMemo(() => appliedFilters, [appliedFilters])

  useEffect(() => {
    if (!token) return
    let active = true
    setIsLoadingAgents(true)
    void sessionService.listAgentOptions(token).then((result) => {
      if (active) setAgents(result)
    }).catch((requestError: unknown) => {
      if (active) setAgentError(requestError instanceof Error ? requestError.message : 'Agent 列表加载失败')
    }).finally(() => {
      if (active) setIsLoadingAgents(false)
    })
    return () => { active = false }
  }, [token])

  useEffect(() => {
    if (!token) return
    let active = true
    setIsLoading(true)
    setError(null)
    const params: SessionListParams = { page, page_size: PAGE_SIZE }
    if (filters.agentId) params.agent_id = filters.agentId
    const createdFrom = localDateStart(filters.fromDate)
    const createdTo = localDateEnd(filters.toDate)
    if (createdFrom !== undefined) params.created_from = createdFrom
    if (createdTo !== undefined) params.created_to = createdTo
    void sessionService.list(params, token).then((result) => {
      if (!active) return
      setItems(result.items)
      setTotal(result.total)
      setSelected((current) => current && result.items.some((item) => item.session_id === current.session_id) ? current : null)
    }).catch((requestError: unknown) => {
      if (active) setError(requestError instanceof Error ? requestError.message : '会话列表加载失败')
    }).finally(() => {
      if (active) setIsLoading(false)
    })
    return () => { active = false }
  }, [filters, page, reloadKey, token])

  async function loadSession(item: SessionListItem) {
    if (!token) return
    const requestId = detailRequestId.current + 1
    detailRequestId.current = requestId
    setSelected({ ...item, turn_count: item.turn_count ?? 0, turns: [], turn_total: item.turn_count ?? 0 })
    setIsLoadingDetail(true)
    setDetailError(null)
    try {
      const first = await sessionService.get(item.session_id, { page: 1, page_size: TURN_PAGE_SIZE }, token)
      const pages = Math.ceil(first.turn_total / TURN_PAGE_SIZE)
      const rest = await Promise.all(Array.from({ length: Math.max(0, pages - 1) }, (_, index) =>
        sessionService.get(item.session_id, { page: index + 2, page_size: TURN_PAGE_SIZE }, token),
      ))
      if (detailRequestId.current === requestId) {
        setSelected({ ...first, agent_name: first.agent_name ?? item.agent_name, turn_count: first.turn_count ?? item.turn_count, turns: [first, ...rest].flatMap((result) => result.turns) })
      }
    } catch (requestError) {
      if (detailRequestId.current === requestId) {
        setDetailError(requestError instanceof Error ? requestError.message : '会话详情加载失败')
      }
    } finally {
      if (detailRequestId.current === requestId) setIsLoadingDetail(false)
    }
  }

  function applyFilters(nextAgentId = agentId, useDraftDates = true) {
    setFilterError(null)
    const nextFromDate = useDraftDates ? fromDate : appliedFilters.fromDate
    const nextToDate = useDraftDates ? toDate : appliedFilters.toDate
    const from = localDateStart(nextFromDate)
    const to = localDateStart(nextToDate)
    if (from !== undefined && to !== undefined && from > to) {
      setFilterError('开始日期不能晚于结束日期')
      return
    }
    setAgentId(nextAgentId)
    setAppliedFilters({ agentId: nextAgentId, fromDate: nextFromDate, toDate: nextToDate })
    setSelected(null)
    detailRequestId.current += 1
    setPage(1)
    setReloadKey((value) => value + 1)
  }

  function resetFilters() {
    setAgentId('')
    setFromDate('')
    setToDate('')
    setAppliedFilters({ agentId: '', fromDate: '', toDate: '' })
    setFilterError(null)
    setSelected(null)
    detailRequestId.current += 1
    setPage(1)
    setReloadKey((value) => value + 1)
  }

  function returnToList() {
    detailRequestId.current += 1
    setSelected(null)
    setDetailError(null)
    setIsLoadingDetail(false)
  }

  return (
    <section className="h-full min-h-0 overflow-hidden">
      {selected ? (
        <>
          <header className="flex flex-wrap items-center gap-3 border-b border-[var(--glass-border)] pb-4">
            <Button type="button" variant="outline" size="icon" aria-label="返回会话列表" onClick={returnToList}>
              <ArrowLeft />
            </Button>
            <div className="min-w-0">
              <div className="page-head__eyebrow">工作台 / 会话 / 对话记录</div>
              <h1 className="truncate text-xl font-semibold">{selected.agent_name || '会话详情'}</h1>
              <p className="truncate text-sm text-muted-foreground">{selected.title || '新会话'}</p>
            </div>
          </header>
          <div className="flex justify-end"><div className="inline-flex items-center rounded-lg bg-muted/40 p-0.5" role="group" aria-label="切换视图"><Button type="button" size="sm" variant="ghost" className={detailView === 'conversation' ? 'border-transparent bg-background/80 font-semibold text-[var(--selected-text)] shadow-sm hover:border-transparent hover:bg-background/80' : 'border-transparent bg-transparent text-muted-foreground shadow-none hover:border-transparent hover:bg-transparent'} aria-pressed={detailView === 'conversation'} onClick={() => setDetailView('conversation')}>对话</Button><Button type="button" size="sm" variant="ghost" className={detailView === 'workspace' ? 'border-transparent bg-background/80 font-semibold text-[var(--selected-text)] shadow-sm hover:border-transparent hover:bg-background/80' : 'border-transparent bg-transparent text-muted-foreground shadow-none hover:border-transparent hover:bg-transparent'} aria-pressed={detailView === 'workspace'} onClick={() => setDetailView('workspace')}>工作区</Button></div></div>
          <section aria-label="会话详情" className="mx-auto w-full max-w-4xl px-2 sm:px-5">
            {isLoadingDetail ? (
              <p role="status" className="py-12 text-center text-sm text-muted-foreground">正在加载完整对话记录…</p>
            ) : detailError ? (
              <div className="py-8">
                <p role="alert" className="text-sm text-destructive">{detailError}</p>
                <Button
                  type="button"
                  variant="outline"
                  className="mt-3"
                  onClick={() => {
                    const item = items.find((value) => value.session_id === selected.session_id)
                    if (item) void loadSession(item)
                  }}
                >
                  重试
                </Button>
              </div>
            ) : detailView === 'workspace' ? (
              <div className="min-h-[24rem] overflow-hidden border"><WorkspaceBrowser files={workspace.files} isLoading={workspace.isLoading} error={workspace.error} selectedPath={workspace.selectedPath} previewUrl={workspace.previewUrl} previewText={workspace.previewText} onRefresh={() => void workspace.refresh()} onSelect={(file) => void workspace.select(file)} onDownload={(file) => void workspace.download(file)} onClosePreview={workspace.closePreview} /></div>
            ) : (
              <div className="max-h-[calc(100vh-17rem)] overflow-y-auto">
                {selected.turns.length ? (
                  selected.turns.map((turn) => <TurnItem key={turn.turn_id} turn={turn} agentId={selected.agent_id} sessionId={selected.session_id} token={token ?? ''} />)
                ) : (
                  <p className="py-10 text-center text-sm text-muted-foreground">此会话还没有对话轮次</p>
                )}
              </div>
            )}
          </section>
        </>
      ) : (
        <div className="flex h-full min-h-0 flex-col">
          <header className="page-head">
            <div>
              <div className="page-head__eyebrow">工作台 / 会话</div>
              <h1 className="page-head__title">会话管理</h1>
              <p className="page-head__desc">浏览和查看已保存的正式对话记录。</p>
            </div>
          </header>
          <section aria-label="会话筛选" className="flex flex-wrap items-end gap-3 border-b border-[var(--glass-border)] pb-4">
            <label className="grid min-w-48 gap-1.5 text-xs text-muted-foreground">
              Agent
              <select
                aria-label="按 Agent 筛选"
                className="h-10 rounded-lg border bg-background px-3 text-sm text-foreground"
                value={agentId}
                onChange={(event) => applyFilters(event.target.value, false)}
                disabled={isLoadingAgents}
              >
                <option value="">所有 Agent</option>
                {agents.map((agent) => <option key={agent.agent_id} value={agent.agent_id}>{agent.name}</option>)}
              </select>
            </label>
            <label className="grid gap-1.5 text-xs text-muted-foreground">
              开始日期
              <Input aria-label="开始日期" type="date" value={fromDate} onChange={(event) => setFromDate(event.target.value)} />
            </label>
            <label className="grid gap-1.5 text-xs text-muted-foreground">
              结束日期
              <Input aria-label="结束日期" type="date" value={toDate} onChange={(event) => setToDate(event.target.value)} />
            </label>
            <Button type="button" onClick={() => applyFilters()}><Search />筛选</Button>
            <Button type="button" variant="outline" onClick={resetFilters}>重置</Button>
          </section>
          {filterError && <p role="alert" className="text-sm text-destructive">{filterError}</p>}
          {agentError && <p role="alert" className="text-sm text-destructive">{agentError}</p>}
          {error && <p role="alert" className="rounded-md border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">{error}</p>}
          <section aria-label="会话列表" className="flex min-h-0 min-w-0 flex-1 flex-col">
            <div className="mb-3 flex shrink-0 items-center justify-between">
              <h2 className="text-sm font-semibold">最近会话</h2>
              <span className="text-xs text-muted-foreground">共 {total} 个</span>
            </div>
            {isLoading ? (
              <p role="status" className="py-10 text-center text-sm text-muted-foreground">正在加载会话…</p>
            ) : !items.length ? (
              <div className="rounded-lg border border-dashed p-10 text-center">
                <CalendarDays className="mx-auto mb-3 h-6 w-6 text-muted-foreground" />
                <p className="text-sm font-medium">没有符合条件的会话</p>
              </div>
            ) : (
              <div className="min-h-0 flex-1 overflow-y-auto overflow-x-auto rounded-lg border">
                <table className="w-full min-w-[620px] text-sm">
                  <thead className="sticky top-0 z-10 bg-card/75 text-left text-xs text-muted-foreground shadow-sm backdrop-blur-md border-b border-[var(--glass-border-hi)]">
                    <tr>
                      <th scope="col" className="px-4 py-3 font-medium">Title</th>
                      <th scope="col" className="w-56 px-4 py-3 font-medium">Session ID</th>
                      <th scope="col" className="w-24 px-4 py-3 text-right font-medium">轮数</th>
                      <th scope="col" className="w-48 px-4 py-3 font-medium">Agent</th>
                      <th scope="col" className="w-52 px-4 py-3 font-medium">时间</th>
                    </tr>
                  </thead>
                  <tbody>
                    {items.map((item) => (
                      <tr
                        key={item.session_id}
                        tabIndex={0}
                        className="cursor-pointer border-t transition-colors hover:bg-muted/40 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring"
                        onClick={() => void loadSession(item)}
                        onKeyDown={(event) => {
                          if (event.key === 'Enter' || event.key === ' ') {
                            event.preventDefault()
                            void loadSession(item)
                          }
                        }}
                      >
                        <td className="max-w-0 px-4 py-3">
                          <span className="block truncate font-medium">{item.title || '新会话'}</span>
                        </td>
                        <td className="max-w-56 px-4 py-3">
                          <span className="block truncate font-mono text-xs" title={item.session_id}>{item.session_id}</span>
                        </td>
                        <td className="px-4 py-3 text-right tabular-nums text-muted-foreground">{item.turn_count}</td>
                        <td className="px-4 py-3">
                          <span className="block truncate">{item.agent_name}</span>
                        </td>
                        <td className="px-4 py-3 text-xs text-muted-foreground">
                          <time>{formatTime(item.last_turn_at ?? item.updated_at)}</time>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            {total > 0 && (
              <div className="mt-3 flex items-center justify-between text-xs text-muted-foreground">
                <span>{page} / {pageCount}</span>
                <div className="flex gap-2">
                  <Button type="button" size="sm" variant="outline" aria-label="上一页" disabled={page <= 1 || isLoading} onClick={() => setPage((value) => value - 1)}><ChevronLeft /></Button>
                  <Button type="button" size="sm" variant="outline" aria-label="下一页" disabled={page >= pageCount || isLoading} onClick={() => setPage((value) => value + 1)}><ChevronRight /></Button>
                </div>
              </div>
            )}
          </section>
        </div>
      )}
    </section>
  )
}
