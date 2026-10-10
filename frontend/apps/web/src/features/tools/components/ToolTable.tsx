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
  onView: (tool: Tool) => void
  onEdit?: (tool: Tool) => void
  onTest?: (tool: Tool) => void
  onToggle?: (tool: Tool) => void
}

export function ToolTable({ tools, isAdmin = false, isLoading, onView, onEdit, onTest, onToggle }: ToolTableProps) {
  if (isLoading) return <div className="py-16 text-center text-sm text-muted-foreground">正在加载工具目录…</div>
  if (!tools.length) return <div className="rounded-lg border border-dashed p-12 text-center"><Wrench className="mx-auto mb-3 h-7 w-7 text-muted-foreground" /><p className="font-medium">暂无匹配工具</p><p className="mt-1 text-sm text-muted-foreground">调整筛选条件后再试。</p></div>
  return <div className="overflow-x-auto rounded-lg border"><table className="w-full min-w-[760px] text-sm"><thead className="bg-muted/50 text-left text-xs text-muted-foreground"><tr><th className="px-4 py-3">工具</th><th className="px-4 py-3">类型</th><th className="px-4 py-3">参数</th><th className="px-4 py-3">状态</th><th className="px-4 py-3 text-right">操作</th></tr></thead><tbody>{tools.map((tool) => <tr key={tool.tool_id} className="border-t hover:bg-muted/30"><td className="px-4 py-3"><p className="font-medium">{tool.name}</p><p className="max-w-[320px] truncate text-xs text-muted-foreground">{tool.description}</p></td><td className="px-4 py-3"><Badge tone={tool.tool_type === 'builtin' ? 'ai' : 'info'}>{tool.tool_type === 'builtin' ? '内置' : 'HTTP'}</Badge></td><td className="px-4 py-3 text-muted-foreground">{toolParameters(tool).length}</td><td className="px-4 py-3"><div className="flex items-center gap-2">{tool.enabled ? <Badge tone="success">已启用</Badge> : <Badge tone="warning">已禁用</Badge>}{!tool.implementation_available && <Badge tone="danger">不可用</Badge>}</div></td><td className="px-4 py-3"><div className="flex items-center justify-end gap-2">{isAdmin && tool.tool_type === 'http' && <Button type="button" size="icon" variant="ghost" title="编辑" aria-label={`编辑 ${tool.name}`} onClick={() => onEdit?.(tool)}><Pencil /></Button>}{isAdmin && <Button type="button" size="icon" variant="ghost" title="测试" aria-label={`测试 ${tool.name}`} onClick={() => onTest?.(tool)}><Play /></Button>}<Button type="button" size="icon" variant="ghost" title="查看详情" aria-label={`查看 ${tool.name}`} onClick={() => onView(tool)}><Eye /></Button>{isAdmin && <Switch checked={tool.enabled} aria-label={`${tool.enabled ? '禁用' : '启用'} ${tool.name}`} onCheckedChange={() => onToggle?.(tool)} />}</div></td></tr>)}</tbody></table></div>
}
