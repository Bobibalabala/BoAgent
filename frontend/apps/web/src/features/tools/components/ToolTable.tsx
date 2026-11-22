import { Eye, Pencil, Play, Wrench } from 'lucide-react'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Switch } from '@/components/ui/switch'
import type { Tool } from '../types'
import { toolParameters } from '../types'

interface ToolTableProps {
  tools: Tool[]
  isAdmin?: boolean
  isLoading: boolean
  viewMode?: 'card' | 'list'
  onView: (tool: Tool) => void
  onEdit?: (tool: Tool) => void
  onTest?: (tool: Tool) => void
  onToggle?: (tool: Tool) => void
}

function ToolActions({ tool, isAdmin, onView, onEdit, onTest }: { tool: Tool; isAdmin: boolean; onView: (tool: Tool) => void; onEdit?: (tool: Tool) => void; onTest?: (tool: Tool) => void }) {
  return <>
    {isAdmin && tool.tool_type === 'http' && <Button type="button" size="icon" variant="ghost" title="编辑" aria-label={`编辑 ${tool.name}`} onClick={() => onEdit?.(tool)}><Pencil /></Button>}
    {isAdmin && <Button type="button" size="icon" variant="ghost" title="测试" aria-label={`测试 ${tool.name}`} onClick={() => onTest?.(tool)}><Play /></Button>}
    <Button type="button" size="icon" variant="ghost" title="查看详情" aria-label={`查看 ${tool.name}`} onClick={() => onView(tool)}><Eye /></Button>
  </>
}

function StatusBadges({ tool }: { tool: Tool }) {
  return <div className="flex flex-wrap items-center gap-2">
    {!tool.implementation_available && <Badge tone="danger">不可用</Badge>}
  </div>
}

function EnabledSwitch({ tool, isAdmin, onToggle }: { tool: Tool; isAdmin: boolean; onToggle?: (tool: Tool) => void }) {
  if (!isAdmin) return null
  return <Switch checked={tool.enabled} aria-label={`${tool.enabled ? '禁用' : '启用'} ${tool.name}`} onCheckedChange={() => onToggle?.(tool)} />
}

export function ToolTable({ tools, isAdmin = false, isLoading, viewMode = 'list', onView, onEdit, onTest, onToggle }: ToolTableProps) {
  if (isLoading) return <div className="py-16 text-center text-sm text-muted-foreground">正在加载工具目录…</div>
  if (!tools.length) return <div className="rounded-lg border border-dashed p-12 text-center"><Wrench className="mx-auto mb-3 h-7 w-7 text-muted-foreground" /><p className="font-medium">暂无匹配工具</p><p className="mt-1 text-sm text-muted-foreground">调整筛选条件后再试。</p></div>

  if (viewMode === 'card') {
    return <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3" style={{ gridAutoRows: '1fr' }}>
      {tools.map((tool) => (
        <article key={tool.tool_id} className="glass-card glass-card--lift flex h-full flex-col p-4">
          <div className="flex items-start justify-between gap-3">
            <div className="flex min-w-0 flex-col items-start gap-2">
              <div className="ac-icon"><Wrench /></div>
              <h3 className="w-full truncate text-left font-semibold">{tool.name}</h3>
            </div>
            <Badge tone={tool.tool_type === 'builtin' ? 'ai' : 'info'}>{tool.tool_type === 'builtin' ? '内置' : 'HTTP'}</Badge>
          </div>
          <p className="mt-2 line-clamp-2 min-h-10 text-sm text-muted-foreground">{tool.description || '暂无描述'}</p>
          <div className="mt-1 flex items-center justify-between gap-2 text-xs text-muted-foreground">
            <span>{toolParameters(tool).length} 个参数</span>
            <StatusBadges tool={tool} />
          </div>
          <div className="mt-auto flex items-center justify-end gap-1 pt-3">
            <ToolActions tool={tool} isAdmin={isAdmin} onView={onView} onEdit={onEdit} onTest={onTest} />
            <span className="ml-2"><EnabledSwitch tool={tool} isAdmin={isAdmin} onToggle={onToggle} /></span>
          </div>
        </article>
      ))}
    </div>
  }

  return <div className="overflow-x-auto rounded-lg border"><table className="w-full min-w-[760px] text-sm"><thead className="sticky top-0 z-10 bg-card/75 text-left text-xs text-muted-foreground shadow-sm backdrop-blur-md border-b border-[var(--glass-border-hi)]"><tr><th className="px-4 py-3">工具</th><th className="px-4 py-3">类型</th><th className="px-4 py-3">参数</th><th className="px-4 py-3">状态</th><th className="px-4 py-3 text-right">操作</th></tr></thead><tbody>{tools.map((tool) => <tr key={tool.tool_id} className="border-t hover:bg-muted/30"><td className="px-4 py-3"><p className="font-medium">{tool.name}</p><p className="max-w-[320px] truncate text-xs text-muted-foreground">{tool.description}</p></td><td className="px-4 py-3"><Badge tone={tool.tool_type === 'builtin' ? 'ai' : 'info'}>{tool.tool_type === 'builtin' ? '内置' : 'HTTP'}</Badge></td><td className="px-4 py-3 text-muted-foreground">{toolParameters(tool).length}</td><td className="px-4 py-3"><StatusBadges tool={tool} /></td><td className="px-4 py-3"><div className="flex items-center justify-end gap-2"><ToolActions tool={tool} isAdmin={isAdmin} onView={onView} onEdit={onEdit} onTest={onTest} /><EnabledSwitch tool={tool} isAdmin={isAdmin} onToggle={onToggle} /></div></td></tr>)}</tbody></table></div>
}
