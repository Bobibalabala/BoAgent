import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import type { Tool } from '../types'
import { toolParameters } from '../types'
import { ToolTestPanel } from './ToolTestPanel'

interface ToolDetailsDialogProps {
  tool: Tool | null
  token: string
  isAdmin?: boolean
  onOpenChange: (open: boolean) => void
  onEdit?: (tool: Tool) => void
}

export function ToolDetailsDialog({ tool, token, isAdmin = false, onOpenChange, onEdit }: ToolDetailsDialogProps) {
  return <Dialog open={tool !== null} onOpenChange={onOpenChange}><DialogContent className="max-w-3xl"><DialogHeader><DialogTitle className="flex items-center gap-2">{tool?.name}{tool && <Badge tone={tool.tool_type === 'builtin' ? 'ai' : 'info'}>{tool.tool_type === 'builtin' ? '内置' : 'HTTP'}</Badge>}</DialogTitle><DialogDescription>{tool?.description}</DialogDescription></DialogHeader>{tool && <div className="space-y-5"><div className="grid gap-3 rounded-md border p-4 text-sm sm:grid-cols-3"><div><p className="text-xs text-muted-foreground">工具 ID</p><p className="mt-1 break-all font-mono text-xs">{tool.tool_id}</p></div><div><p className="text-xs text-muted-foreground">版本</p><p className="mt-1">v{tool.version}</p></div><div><p className="text-xs text-muted-foreground">状态</p><p className="mt-1">{tool.enabled ? '已启用' : '已禁用'} · {tool.implementation_available ? '实现可用' : '实现不可用'}</p></div></div>{tool.tool_type === 'http' && <div className="space-y-2 rounded-md border p-4 text-sm"><p className="font-medium">请求配置</p><p className="font-mono text-xs">{tool.config.method} {tool.config.url}</p><p className="text-xs text-muted-foreground">响应模式：{tool.config.response_mode ?? 'auto'} · 超时：{tool.config.timeout ?? 30} 秒</p></div>}<div className="space-y-2 rounded-md border p-4"><p className="font-medium">输入参数</p>{toolParameters(tool).length ? <div className="space-y-2">{toolParameters(tool).map((parameter) => <div key={parameter.name} className="flex items-center justify-between border-b pb-2 text-sm last:border-0 last:pb-0"><span><span className="font-mono">{parameter.name}</span><span className="ml-2 text-xs text-muted-foreground">{parameter.description}</span></span><Badge>{parameter.type}{parameter.required ? ' · 必填' : ''}</Badge></div>)}</div> : <p className="text-sm text-muted-foreground">无输入参数</p>}</div>{isAdmin && <ToolTestPanel tool={tool} token={token} />}<div className="flex justify-end gap-2 border-t pt-4">{isAdmin && tool.tool_type === 'http' && <Button variant="outline" onClick={() => onEdit?.(tool)}>编辑 HTTP 工具</Button>}<Button variant="ghost" onClick={() => onOpenChange(false)}>关闭</Button></div></div>}</DialogContent></Dialog>
}
