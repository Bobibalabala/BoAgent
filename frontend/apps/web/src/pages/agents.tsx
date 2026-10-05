import { Grid2X2, List, Plus, Search, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'

import { AgentList } from '@/features/agents/components/AgentList'
import { useAgentStore } from '@/features/agents/stores'
import { useAuthStore } from '@/shared/stores/auth'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Toast, type ToastTone } from '@/components/ui/toast'

export function AgentsPage() {
  const token = useAuthStore((state) => state.accessToken)
  const navigate = useNavigate()
  const agents = useAgentStore((state) => state.agents)
  const total = useAgentStore((state) => state.total)
  const isLoading = useAgentStore((state) => state.isLoading)
  const error = useAgentStore((state) => state.error)
  const params = useAgentStore((state) => state.params)
  const setKeyword = useAgentStore((state) => state.setKeyword)
  const setPage = useAgentStore((state) => state.setPage)
  const fetchAgents = useAgentStore((state) => state.fetchAgents)
  const removeAgent = useAgentStore((state) => state.removeAgent)
  const [toast, setToast] = useState<{ message: string; tone: ToastTone } | null>(null)
  const [viewMode, setViewMode] = useState<'card' | 'list'>('card')
  const pageCount = Math.max(1, Math.ceil(total / params.page_size))

  useEffect(() => {
    if (token) void fetchAgents(token)
  }, [fetchAgents, params.keyword, params.page, token])

  const onActionResult = (message: string, tone: ToastTone = 'error') => {
    setToast({ message, tone })
  }

  async function refreshAfterAction(action: 'duplicate' | 'archive' | 'delete' | 'toggle', agentId: string) {
    if (action === 'delete') removeAgent(agentId)
    if (token) await fetchAgents(token)
  }

  return <section className="mx-auto max-w-7xl space-y-5"><header className="flex flex-wrap items-end justify-between gap-4"><div><h1 className="text-2xl font-semibold">Agents</h1><p className="mt-1 text-sm text-muted-foreground">管理和配置你的 Agent。</p></div><div className="flex items-center gap-2"><Button type="button" onClick={() => navigate('/agents/new')}><Plus />创建 Agent</Button><div className="flex items-center gap-1 rounded-md border p-1"><Button type="button" size="icon" variant={viewMode === 'card' ? 'secondary' : 'ghost'} aria-label="卡片视图" title="卡片视图" onClick={() => setViewMode('card')}><Grid2X2 /></Button><Button type="button" size="icon" variant={viewMode === 'list' ? 'secondary' : 'ghost'} aria-label="列表视图" title="列表视图" onClick={() => setViewMode('list')}><List /></Button></div></div></header><div className="flex flex-wrap items-center gap-2 border-b pb-4"><div className="relative min-w-64 flex-1"><Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" /><Input aria-label="Agent 搜索" className="h-9 pl-9" placeholder="搜索 Agent 名称或描述" value={params.keyword ?? ''} onChange={(event) => setKeyword(event.target.value)} /> </div>{params.keyword && <Button variant="ghost" className="h-9" onClick={() => setKeyword('')}><X />清除</Button>}</div>{error && <p role="alert" className="rounded-md border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">{error}</p>}<AgentList agents={agents} isLoading={isLoading} onChanged={refreshAfterAction} onError={(message) => onActionResult(message, 'error')} onSuccess={(message) => onActionResult(message, 'success')} viewMode={viewMode} />{toast && <Toast message={toast.message} tone={toast.tone} onClose={() => setToast(null)} />}{total > 0 && <div className="flex items-center justify-between text-sm text-muted-foreground"><span>共 {total} 个 Agent</span><div className="flex items-center gap-2"><Button variant="outline" size="sm" disabled={params.page <= 1} onClick={() => setPage(params.page - 1)}>上一页</Button><span>{params.page} / {pageCount}</span><Button variant="outline" size="sm" disabled={params.page >= pageCount} onClick={() => setPage(params.page + 1)}>下一页</Button></div></div>}</section>
}
