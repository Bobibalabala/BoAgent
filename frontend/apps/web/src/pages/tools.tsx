import { Grid2X2, List, Plus, Search } from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { useAuthStore } from '@/shared/stores/auth'

import { ToolDetailsDialog } from '@/features/tools/components/ToolDetailsDialog'
import { ToolForm } from '@/features/tools/components/ToolForm'
import { ToolTable } from '@/features/tools/components/ToolTable'
import { toolService } from '@/features/tools/services'
import { filterTools, useToolStore } from '@/features/tools/stores'
import type { Tool, ToolFormValues } from '@/features/tools/types'

interface ToolCatalogPageProps {
  admin?: boolean
}

export function ToolCatalogPage({ admin = false }: ToolCatalogPageProps) {
  const token = useAuthStore((state) => state.accessToken)
  const tools = useToolStore((state) => state.tools)
  const filters = useToolStore((state) => state.filters)
  const setFilters = useToolStore((state) => state.setFilters)
  const isLoading = useToolStore((state) => state.isLoading)
  const error = useToolStore((state) => state.error)
  const fetchTools = useToolStore((state) => state.fetchTools)
  const [selected, setSelected] = useState<Tool | null>(null)
  const [editing, setEditing] = useState<Tool | null | undefined>(undefined)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)
  const [viewMode, setViewMode] = useState<'card' | 'list'>('card')

  useEffect(() => { if (token) void fetchTools(token, admin) }, [admin, fetchTools, token])

  async function refresh() { if (token) await fetchTools(token, admin) }
  async function save(values: ToolFormValues) {
    if (!token) return
    setIsSubmitting(true); setActionError(null)
    try { if (editing) await toolService.update(editing.tool_id, values, token); else await toolService.create(values, token); setEditing(undefined); await refresh() }
    catch (caught) { setActionError(caught instanceof Error ? caught.message : '保存工具失败') }
    finally { setIsSubmitting(false) }
  }
  async function toggle(tool: Tool) {
    if (!token || !window.confirm(`确认${tool.enabled ? '禁用' : '启用'}“${tool.name}”吗？`)) return
    try { await toolService.setEnabled(tool.tool_id, !tool.enabled, token); await refresh(); if (selected?.tool_id === tool.tool_id) setSelected({ ...selected, enabled: !tool.enabled }) }
    catch (caught) { setActionError(caught instanceof Error ? caught.message : '状态更新失败') }
  }

  const visibleTools = useMemo(() => filterTools(tools, filters), [filters, tools])
  return <section className="tools-page flex h-full min-h-0 max-w-7xl flex-col space-y-5 overflow-hidden"><header className="page-head"><div><div className="page-head__eyebrow">目录 / Tools</div><h1 className="page-head__title">{admin ? '工具管理' : '工具目录'}</h1><p className="page-head__desc">{admin ? '管理平台共享工具并验证运行可用性。' : '浏览可绑定到 Agent 的工具。'}</p></div><div className="head-actions">{admin && <Button onClick={() => setEditing(null)}><Plus />添加 HTTP 工具</Button>}<div className="flex items-center gap-1 rounded-xl border border-[var(--glass-border)] bg-[var(--glass)] p-1"><Button type="button" size="icon" variant={viewMode === 'card' ? 'secondary' : 'ghost'} aria-label="卡片视图" title="卡片视图" onClick={() => setViewMode('card')}><Grid2X2 /></Button><Button type="button" size="icon" variant={viewMode === 'list' ? 'secondary' : 'ghost'} aria-label="列表视图" title="列表视图" onClick={() => setViewMode('list')}><List /></Button></div></div></header>{(error || actionError) && <p role="alert" className="rounded-md border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">{error || actionError}</p>}<div className="flex flex-wrap gap-2"><div className="relative min-w-[220px] flex-1"><Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" /><Input className="pl-9" placeholder="搜索工具名称或描述" value={filters.keyword} onChange={(event) => setFilters({ ...filters, keyword: event.target.value })} /></div><select aria-label="工具类型" className="h-10 rounded-[12px] border border-[var(--glass-border)] bg-[var(--glass)] px-3 text-sm backdrop-blur-md" value={filters.type} onChange={(event) => setFilters({ ...filters, type: event.target.value as typeof filters.type })}><option value="all">全部类型</option><option value="builtin">内置</option><option value="http">HTTP</option></select>{admin && <select aria-label="工具状态" className="h-10 rounded-[12px] border border-[var(--glass-border)] bg-[var(--glass)] px-3 text-sm backdrop-blur-md" value={filters.enabled} onChange={(event) => setFilters({ ...filters, enabled: event.target.value as typeof filters.enabled })}><option value="all">全部状态</option><option value="enabled">已启用</option><option value="disabled">已禁用</option></select>}</div><div className="min-h-0 flex-1 overflow-y-auto"><ToolTable tools={visibleTools} isAdmin={admin} isLoading={isLoading} viewMode={viewMode} onView={setSelected} onEdit={setEditing} onTest={setSelected} onToggle={(tool) => void toggle(tool)} /></div><ToolDetailsDialog tool={selected} token={token ?? ''} isAdmin={admin} onOpenChange={(open) => { if (!open) setSelected(null) }} onEdit={(tool) => { setSelected(null); setEditing(tool) }} /><Dialog open={editing !== undefined} onOpenChange={(open) => { if (!open) { setEditing(undefined); setActionError(null) } }}><DialogContent className="max-w-3xl"><DialogHeader><DialogTitle>{editing ? '编辑 HTTP 工具' : '添加 HTTP 工具'}</DialogTitle><DialogDescription>保存后可在详情中使用已保存配置测试工具。</DialogDescription></DialogHeader>{actionError && <p role="alert" className="mb-3 text-sm text-destructive">{actionError}</p>}<ToolForm key={editing?.tool_id ?? 'new'} tool={editing} isSubmitting={isSubmitting} onSubmit={save} onCancel={() => setEditing(undefined)} /></DialogContent></Dialog><div className="flex flex-wrap gap-2 text-xs text-muted-foreground"><Badge tone="info">{visibleTools.length} 个工具</Badge>{admin && <span className="self-center">启停和测试仅管理员可用</span>}</div></section>
}
