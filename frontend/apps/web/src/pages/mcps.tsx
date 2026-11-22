import { Pencil, Plus, RefreshCw, Trash2 } from 'lucide-react'
import { useEffect, useState } from 'react'

import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Switch } from '@/components/ui/switch'
import { Textarea } from '@/components/ui/textarea'
import { Toast, type ToastTone } from '@/components/ui/toast'
import { mcpService } from '@/features/mcps/services'
import type { Mcp, McpFormValues, McpTool, McpTransport } from '@/features/mcps/types'
import { mcpToFormValues } from '@/features/mcps/types'
import { useAuthStore } from '@/shared/stores/auth'

const emptyValues: McpFormValues = {
  name: '',
  description: '',
  tool_namespace: '',
  transport: 'streamable_http',
  config: { url: '', command: '', args: [], cwd: '', env: {}, headers: {}, auth_config: null, timeout: 30, enabled: true },
}

export function McpManagementPage() {
  const token = useAuthStore((state) => state.accessToken)
  const [items, setItems] = useState<Mcp[]>([])
  const [editing, setEditing] = useState<Mcp | null | undefined>(undefined)
  const [values, setValues] = useState<McpFormValues>(emptyValues)
  const [discovery, setDiscovery] = useState<{ mcp: Mcp; tools: McpTool[] } | null>(null)
  const [loading, setLoading] = useState(false)
  const [discovering, setDiscovering] = useState<string | null>(null)
  const [toast, setToast] = useState<{ message: string; tone: ToastTone } | null>(null)

  function notify(message: string, tone: ToastTone = 'error') {
    setToast({ message, tone })
  }

  async function refresh() {
    if (!token) return
    setLoading(true)
    try {
      const result = await mcpService.list(token)
      setItems(result.items)
    } catch (error) {
      notify(error instanceof Error ? error.message : 'MCP 列表加载失败')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void refresh()
  }, [token])

  async function save() {
    if (!token) return
    try {
      if (editing) await mcpService.update(editing.mcp_id, values, token)
      else await mcpService.create(values, token)
      setEditing(undefined)
      await refresh()
    } catch (error) {
      notify(error instanceof Error ? error.message : '保存 MCP 失败')
    }
  }

  async function toggle(item: Mcp) {
    if (!token) return
    try {
      await mcpService.setEnabled(item.mcp_id, !item.enabled, token)
      await refresh()
    } catch (error) {
      notify(error instanceof Error ? error.message : '更新 MCP 状态失败')
    }
  }

  async function remove(item: Mcp) {
    if (!token || !window.confirm(`确认删除“${item.name}”吗？`)) return
    try {
      await mcpService.remove(item.mcp_id, token)
      await refresh()
    } catch (error) {
      notify(error instanceof Error ? error.message : '删除 MCP 失败')
    }
  }

  async function discover(item: Mcp) {
    if (!token) return
    setDiscovering(item.mcp_id)
    try {
      const result = await mcpService.discover(item.mcp_id, token)
      setDiscovery({ mcp: item, tools: result.tools })
    } catch (error) {
      notify(error instanceof Error ? error.message : 'MCP 工具发现失败')
    } finally {
      setDiscovering(null)
    }
  }

  function editItem(item: Mcp) {
    setValues(mcpToFormValues(item))
    setEditing(item)
  }

  function createNew() {
    setValues(emptyValues)
    setEditing(null)
  }

  return (
    <section className="mcps-page flex h-full min-h-0 max-w-7xl flex-col space-y-5 overflow-hidden">
      <header className="page-head"><div><div className="page-head__eyebrow">管理 / MCP</div><h1 className="page-head__title">MCP 管理</h1><p className="page-head__desc">管理外部 MCP 服务，实时发现原始工具名；认证信息仅显示掩码。</p></div><Button onClick={createNew}><Plus />添加 MCP</Button></header>

      {loading && <p className="text-sm text-muted-foreground">正在加载…</p>}

      <div className="min-h-0 flex-1 overflow-y-auto"><div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3" style={{ gridAutoRows: '1fr' }}>
        {items.map((item) => (
          <article key={item.mcp_id} className="glass-card glass-card--lift flex h-full flex-col p-4">
            <div className="flex items-start justify-between gap-3">
              <div className="flex min-w-0 flex-col items-start gap-2">
                <div className="ac-icon"><RefreshCw /></div>
                <h2 className="w-full truncate text-left font-semibold">{item.name}</h2>
              </div>
              <Switch aria-label={`${item.name} 启用`} checked={item.enabled} onCheckedChange={() => void toggle(item)} />
            </div>
            <p className="mt-2 line-clamp-2 min-h-10 text-sm text-muted-foreground">{item.description || '暂无描述'}</p>
            <code className="mt-1 block truncate text-xs text-muted-foreground">
              {item.tool_namespace} · {item.transport}
            </code>
            <div className="mt-auto flex justify-end gap-1 pt-3">
              <Button size="icon" variant="ghost" title={discovering === item.mcp_id ? '发现中…' : '实时发现'} aria-label={`发现 ${item.name}`} disabled={discovering === item.mcp_id} onClick={() => void discover(item)}>
                <RefreshCw className={discovering === item.mcp_id ? 'animate-spin' : undefined} />
              </Button>
              <Button size="icon" variant="ghost" title="编辑" aria-label={`编辑 ${item.name}`} onClick={() => editItem(item)}>
                <Pencil />
              </Button>
              <Button size="icon" variant="ghost" title="删除" aria-label={`删除 ${item.name}`} onClick={() => void remove(item)}>
                <Trash2 />
              </Button>
            </div>
          </article>
        ))}
        {!loading && !items.length && (
          <p className="rounded-lg border border-dashed p-8 text-center text-sm text-muted-foreground sm:col-span-2 xl:col-span-3">暂无 MCP 配置。</p>
        )}
      </div>
      </div>

      <Dialog open={editing !== undefined} onOpenChange={(open) => { if (!open) setEditing(undefined) }}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{editing ? '编辑 MCP' : '添加 MCP'}</DialogTitle>
            <DialogDescription>保存连接配置后，可从 Agent 编辑器实时发现工具。</DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <label className="block text-sm font-medium">
              名称
              <Input
                className="mt-2"
                value={values.name}
                onChange={(event) => setValues({ ...values, name: event.target.value })}
              />
            </label>
            <label className="block text-sm font-medium">
              描述
              <Textarea
                className="mt-2"
                value={values.description}
                onChange={(event) => setValues({ ...values, description: event.target.value })}
              />
            </label>
            <label className="block text-sm font-medium">
              Tool namespace
              <Input
                className="mt-2"
                value={values.tool_namespace}
                onChange={(event) => setValues({ ...values, tool_namespace: event.target.value })}
                placeholder="留空自动生成"
              />
            </label>
            <label className="block text-sm font-medium">
              传输方式
              <select
                className="mt-2 h-9 w-full rounded-md border bg-background px-3 text-sm"
                value={values.transport}
                onChange={(event) => setValues({ ...values, transport: event.target.value as McpTransport })}
              >
                <option value="streamable_http">Streamable HTTP</option>
                <option value="sse">SSE</option>
                <option value="stdio">STDIO</option>
              </select>
            </label>
            {values.transport === 'stdio' ? (
              <label className="block text-sm font-medium">
                Command
                <Input
                  className="mt-2"
                  value={values.config.command ?? ''}
                  onChange={(event) => setValues({ ...values, config: { ...values.config, command: event.target.value } })}
                />
              </label>
            ) : (
              <label className="block text-sm font-medium">
                URL
                <Input
                  className="mt-2"
                  value={values.config.url ?? ''}
                  onChange={(event) => setValues({ ...values, config: { ...values.config, url: event.target.value } })}
                  placeholder="https://example.com/mcp"
                />
              </label>
            )}
            <Button className="w-full" onClick={() => void save()}>
              保存 MCP
            </Button>
          </div>
        </DialogContent>
      </Dialog>

      <Dialog open={discovery !== null} onOpenChange={(open) => { if (!open) setDiscovery(null) }}>
        <DialogContent className="max-w-3xl">
          <DialogHeader>
            <DialogTitle>实时发现 · {discovery?.mcp.name}</DialogTitle>
            <DialogDescription>
              共 {discovery?.tools.length ?? 0} 个工具 · 原始工具名（运行时将自动加上 namespace 前缀）
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-3">
            {discovery?.tools.length ? (
              discovery.tools.map((tool) => (
                <article key={tool.name} className="rounded-md border bg-muted/30 p-4">
                  <code className="rounded bg-muted px-1.5 py-0.5 text-xs font-semibold text-foreground">{tool.name}</code>
                  <p className="mt-2 text-sm text-muted-foreground">
                    {tool.description || '暂无描述'}
                  </p>
                  {Object.keys(tool.input_schema?.properties ?? {}).length > 0 && (
                    <details className="mt-2">
                      <summary className="cursor-pointer text-xs text-muted-foreground">输入参数 Schema</summary>
                      <pre className="mt-2 max-h-48 overflow-auto rounded bg-background p-3 text-xs">
                        {JSON.stringify(tool.input_schema, null, 2)}
                      </pre>
                    </details>
                  )}
                </article>
              ))
            ) : (
              <p className="rounded-md border border-dashed p-8 text-center text-sm text-muted-foreground">
                该 MCP 未暴露任何工具。
              </p>
            )}
          </div>
        </DialogContent>
      </Dialog>

      {toast && <Toast message={toast.message} tone={toast.tone} onClose={() => setToast(null)} />}
    </section>
  )
}
