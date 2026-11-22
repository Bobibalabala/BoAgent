import { Archive, Bot, Copy, Pencil, Play, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'

import { AgentStatusBadge } from '@/features/agents/components/AgentStatusBadge'
import { InvokeDialog } from '@/features/agents/components/InvokeDialog'
import { agentService } from '@/features/agents/services'
import type { Agent } from '@/features/agents/types'
import { useAuthStore } from '@/shared/stores/auth'

import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Switch } from '@/components/ui/switch'

interface AgentListProps {
  agents: Agent[]
  isLoading: boolean
  onChanged: (action: Action, agentId: string, enabled?: boolean) => Promise<void>
  onError: (message: string) => void
  onSuccess: (message: string) => void
  viewMode: 'card' | 'list'
}

type Action = 'duplicate' | 'archive' | 'delete' | 'toggle'

function formatTime(timestamp: number) {
  return new Intl.DateTimeFormat('zh-CN', { dateStyle: 'medium', timeStyle: 'short' }).format(timestamp)
}

export function AgentList({ agents, isLoading, onChanged, onError, onSuccess, viewMode }: AgentListProps) {
  const token = useAuthStore((state) => state.accessToken)
  const navigate = useNavigate()
  const [selected, setSelected] = useState<{ agent: Agent; action: Exclude<Action, 'toggle'> } | null>(null)
  const [invoking, setInvoking] = useState<Agent | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [togglingIds, setTogglingIds] = useState<Set<string>>(() => new Set())
  const [enabledOverrides, setEnabledOverrides] = useState<Record<string, boolean>>({})

  async function toggleEnabled(agent: Agent, enabled: boolean) {
    if (!token || togglingIds.has(agent.agent_id)) return
    setTogglingIds((current) => new Set(current).add(agent.agent_id))
    setEnabledOverrides((current) => ({ ...current, [agent.agent_id]: enabled }))
    try {
      await agentService.setEnabled(agent.agent_id, enabled, token)
      await onChanged('toggle', agent.agent_id, enabled)
      onSuccess(enabled ? `已启用“${agent.name}”` : `已禁用“${agent.name}”`)
    } catch (error) {
      setEnabledOverrides((current) => {
        const next = { ...current }
        delete next[agent.agent_id]
        return next
      })
      onError(error instanceof Error ? error.message : '切换 Agent 状态失败，请稍后重试')
    } finally {
      setTogglingIds((current) => {
        const next = new Set(current)
        next.delete(agent.agent_id)
        return next
      })
    }
  }

  async function confirmAction() {
    if (!token || !selected) return
    setIsSubmitting(true)
    try {
      const result = selected.action === 'duplicate'
        ? await agentService.duplicate(selected.agent.agent_id, token)
        : selected.action === 'archive'
          ? await agentService.archive(selected.agent.agent_id, token)
          : await agentService.remove(selected.agent.agent_id, token)
      const action = selected.action
      const agentId = selected.agent.agent_id
      setSelected(null)
      await onChanged(action, agentId)
      if (action === 'duplicate') onSuccess(`已复制“${result.name}”`)
    } catch (error) {
      onError(error instanceof Error ? error.message : '操作失败，请稍后重试')
    } finally {
      setIsSubmitting(false)
    }
  }

  if (isLoading) {
    return <div className="space-y-3" aria-label="正在加载 Agent"><div className="h-20 animate-pulse rounded-lg bg-muted" /><div className="h-20 animate-pulse rounded-lg bg-muted" /><div className="h-20 animate-pulse rounded-lg bg-muted" /></div>
  }

  if (!agents.length) {
    return <div className="rounded-lg border border-dashed p-12 text-center"><Bot className="mx-auto mb-3 h-8 w-8 text-muted-foreground" /><p className="font-medium">还没有 Agent</p><p className="mt-1 text-sm text-muted-foreground">创建一个 Agent，开始配置模型、提示词和资源。</p></div>
  }

  const actionLabels: Record<Exclude<Action, 'toggle'>, { title: string; description: string; confirm: string }> = {
    duplicate: { title: '复制 Agent', description: `将创建“${selected?.agent.name}-复制版”草稿。`, confirm: '确认复制' },
    archive: { title: '归档 Agent', description: '归档后它将不再出现在默认列表中。', confirm: '确认归档' },
    delete: { title: '删除 Agent', description: 'Agent 将被软删除，不会永久删除历史数据。', confirm: '删除 Agent' },
  }
  const switchFor = (agent: Agent) => {
    const enabled = enabledOverrides[agent.agent_id] ?? agent.enabled
    return <Switch checked={enabled} disabled={togglingIds.has(agent.agent_id)} aria-label={`${enabled ? '禁用' : '启用'} ${agent.name}`} onCheckedChange={(checked) => void toggleEnabled(agent, checked)} />
  }

  if (viewMode === 'card') {
    return <><div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3" style={{ gridAutoRows: '1fr' }}>{agents.map((agent) => <article key={agent.agent_id} data-testid={`agent-card-${agent.agent_id}`} role="link" tabIndex={0} aria-label={`打开 ${agent.name} 编辑器`} className="group glass-card glass-card--lift relative cursor-pointer p-4 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background" onClick={() => navigate(`/agents/${agent.agent_id}`)} onKeyDown={(event) => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); navigate(`/agents/${agent.agent_id}`) } }}><div className="pointer-events-none relative flex h-full flex-col"><div className="flex items-start justify-between gap-3"><div className="flex min-w-0 flex-col items-start gap-2"><div className="ac-icon"><Bot /></div><h3 className="w-full truncate text-left font-semibold">{agent.name}</h3></div><span className="pointer-events-auto flex shrink-0 items-center gap-2" onClick={(event) => event.stopPropagation()} onKeyDown={(event) => event.stopPropagation()}><AgentStatusBadge status={agent.status} draftLabel="待发布" />{switchFor(agent)}</span></div><p className="mt-2 line-clamp-2 min-h-10 text-sm text-muted-foreground">{agent.description || '暂无描述'}</p>{agent.published_version ? <p className="mt-1 truncate text-xs"><span className="text-muted-foreground">发布版本：</span><span className="text-[var(--teal)]">v{agent.published_version_number ?? '未知'} · {agent.published_name || agent.name}</span></p> : <p className="mt-1 text-xs text-amber-600 dark:text-amber-300">发布版本：待发布</p>}<div className="mt-auto flex items-center justify-between gap-2 pt-3"><span className="text-xs text-muted-foreground">{formatTime(agent.updated_at)}</span><span className="pointer-events-auto flex items-center gap-1 opacity-100 transition-opacity duration-200 md:opacity-60 md:group-hover:opacity-100 md:group-focus-within:opacity-100" onClick={(event) => event.stopPropagation()} onKeyDown={(event) => event.stopPropagation()}><Button size="icon" variant="ghost" aria-label={`调用 ${agent.name}`} title="调用" onClick={() => setInvoking(agent)}><Play /></Button><Button size="icon" variant="ghost" aria-label={`编辑 ${agent.name}`} title="编辑" onClick={() => navigate(`/agents/${agent.agent_id}`)}><Pencil /></Button><Button size="icon" variant="ghost" aria-label={`复制 ${agent.name}`} onClick={() => setSelected({ agent, action: 'duplicate' })}><Copy /></Button><Button size="icon" variant="ghost" aria-label={`删除 ${agent.name}`} onClick={() => setSelected({ agent, action: 'delete' })}><Trash2 /></Button></span></div></div></article>)}</div><Dialog open={selected !== null} onOpenChange={(open) => { if (!open && !isSubmitting) setSelected(null) }}><DialogContent><DialogHeader><DialogTitle>{selected && actionLabels[selected.action].title}</DialogTitle><DialogDescription>{selected && actionLabels[selected.action].description}</DialogDescription></DialogHeader><div className="flex justify-end gap-2"><Button variant="ghost" disabled={isSubmitting} onClick={() => setSelected(null)}>取消</Button><Button variant={selected?.action === 'delete' ? 'destructive' : 'default'} disabled={isSubmitting} onClick={() => void confirmAction()}>{isSubmitting ? '处理中…' : selected && actionLabels[selected.action].confirm}</Button></div></DialogContent></Dialog><InvokeDialog agent={invoking} open={invoking !== null} onOpenChange={(open) => { if (!open) setInvoking(null) }} /></>
  }

  return <><div className="hidden overflow-x-auto rounded-lg border md:block"><table className="w-full min-w-[700px] text-sm"><thead className="sticky top-0 z-10 bg-card/75 text-left text-xs text-muted-foreground shadow-sm backdrop-blur-md border-b border-[var(--glass-border-hi)]"><tr><th className="px-4 py-3">草稿名称</th><th className="px-4 py-3">发布版本</th><th className="px-4 py-3">状态</th><th className="px-4 py-3">更新时间</th><th className="px-4 py-3 text-right">操作</th><th className="px-4 py-3">启用</th></tr></thead><tbody>{agents.map((agent) => <tr key={agent.agent_id} className="border-t transition-colors hover:bg-muted/30"><td className="px-4 py-3"><p className="font-medium">{agent.name}</p></td><td className="px-4 py-3">{agent.published_version ? <div className="space-y-0.5 text-xs"><p className="max-w-md truncate text-[var(--teal)]">{agent.published_name || agent.name}</p><p className="text-muted-foreground">v{agent.published_version_number ?? '未知'}</p></div> : <div className="space-y-0.5 text-xs text-amber-600 dark:text-amber-300"><p>待发布</p><p>待发布</p></div>}</td><td className="px-4 py-3"><AgentStatusBadge status={agent.status} draftLabel="待发布" /></td><td className="px-4 py-3 text-muted-foreground">{formatTime(agent.updated_at)}</td><td className="px-4 py-3"><div className="flex justify-end gap-1"><Button size="icon" variant="ghost" aria-label={`调用 ${agent.name}`} title="调用" onClick={() => setInvoking(agent)}><Play /></Button><Button size="icon" variant="ghost" aria-label={`编辑 ${agent.name}`} title="编辑" onClick={() => navigate(`/agents/${agent.agent_id}`)}><Pencil /></Button><Button size="icon" variant="ghost" aria-label={`复制 ${agent.name}`} title="复制" onClick={() => setSelected({ agent, action: 'duplicate' })}><Copy /></Button><Button size="icon" variant="ghost" aria-label={`归档 ${agent.name}`} title="归档" onClick={() => setSelected({ agent, action: 'archive' })}><Archive /></Button><Button size="icon" variant="ghost" aria-label={`删除 ${agent.name}`} title="删除" onClick={() => setSelected({ agent, action: 'delete' })}><Trash2 /></Button></div></td><td className="px-4 py-3">{switchFor(agent)}</td></tr>)}</tbody></table></div><Dialog open={selected !== null} onOpenChange={(open) => { if (!open && !isSubmitting) setSelected(null) }}><DialogContent><DialogHeader><DialogTitle>{selected && actionLabels[selected.action].title}</DialogTitle><DialogDescription>{selected && actionLabels[selected.action].description}</DialogDescription></DialogHeader><div className="flex justify-end gap-2"><Button variant="ghost" disabled={isSubmitting} onClick={() => setSelected(null)}>取消</Button><Button variant={selected?.action === 'delete' ? 'destructive' : 'default'} disabled={isSubmitting} onClick={() => void confirmAction()}>{isSubmitting ? '处理中…' : selected && actionLabels[selected.action].confirm}</Button></div></DialogContent></Dialog><InvokeDialog agent={invoking} open={invoking !== null} onOpenChange={(open) => { if (!open) setInvoking(null) }} /></>
}
