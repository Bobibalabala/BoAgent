import { LoaderCircle, RefreshCw, Search, Settings2 } from 'lucide-react'
import { useEffect, useMemo, useRef, useState } from 'react'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { mcpService } from '@/features/mcps/services'
import type { Mcp, McpBinding, McpTool } from '@/features/mcps/types'

interface AgentMcpPickerProps {
  bindings: McpBinding[]
  token: string
  onChange: (bindings: McpBinding[]) => void
}

type LoadState = 'idle' | 'loading' | 'ready' | 'error'

function matchesKeyword(value: string, keyword: string) {
  return value.toLowerCase().includes(keyword.trim().toLowerCase())
}

export function AgentMcpPicker({ bindings, token, onChange }: AgentMcpPickerProps) {
  const [options, setOptions] = useState<Mcp[]>([])
  const [mcpKeyword, setMcpKeyword] = useState('')
  const [mcpState, setMcpState] = useState<LoadState>('idle')
  const [selectedMcp, setSelectedMcp] = useState<string | null>(null)
  const [toolKeyword, setToolKeyword] = useState('')
  const [toolsByMcpId, setToolsByMcpId] = useState<Record<string, McpTool[]>>({})
  const [toolStates, setToolStates] = useState<Record<string, LoadState>>({})
  const [reloadMcpList, setReloadMcpList] = useState(0)
  const requestId = useRef(0)

  useEffect(() => {
    let active = true
    setMcpState('loading')
    void mcpService.list(token, { page_size: 100 }).then((result) => {
      if (!active) return
      setOptions(result.items)
      setMcpState('ready')
    }).catch(() => {
      if (active) setMcpState('error')
    })
    return () => { active = false }
  }, [reloadMcpList, token])

  const filteredOptions = useMemo(() => options.filter((mcp) => matchesKeyword(
    `${mcp.name} ${mcp.tool_namespace} ${mcp.description ?? ''}`,
    mcpKeyword,
  )), [mcpKeyword, options])
  const selectedBinding = selectedMcp ? bindings.find((item) => item.mcp_id === selectedMcp) : undefined
  const selectedTools = selectedBinding?.allowed_tools ?? []
  const tools = selectedMcp ? toolsByMcpId[selectedMcp] ?? [] : []
  const toolState = selectedMcp ? toolStates[selectedMcp] ?? 'idle' : 'idle'
  const filteredTools = tools.filter((tool) => matchesKeyword(`${tool.name} ${tool.description}`, toolKeyword))
  const selectedToolCount = selectedTools.includes('*') ? tools.length : selectedTools.length

  async function discover(mcpId: string, force = false) {
    if (!force && toolsByMcpId[mcpId]) return
    const currentRequest = ++requestId.current
    setToolStates((states) => ({ ...states, [mcpId]: 'loading' }))
    try {
      const result = await mcpService.discover(mcpId, token)
      if (currentRequest !== requestId.current) return
      setToolsByMcpId((cached) => ({ ...cached, [mcpId]: result.tools }))
      setToolStates((states) => ({ ...states, [mcpId]: 'ready' }))
    } catch {
      if (currentRequest === requestId.current) setToolStates((states) => ({ ...states, [mcpId]: 'error' }))
    }
  }

  function openToolSelector(mcpId: string) {
    if (!bindings.some((item) => item.mcp_id === mcpId)) {
      onChange([...bindings, { mcp_id: mcpId, allowed_tools: ['*'] }])
    }
    setSelectedMcp(mcpId)
    setToolKeyword('')
    void discover(mcpId)
  }

  function toggleMcp(mcp: Mcp) {
    if (mcp.enabled === false) return
    if (bindings.some((item) => item.mcp_id === mcp.mcp_id)) {
      onChange(bindings.filter((item) => item.mcp_id !== mcp.mcp_id))
      if (selectedMcp === mcp.mcp_id) setSelectedMcp(null)
      return
    }
    onChange([...bindings, { mcp_id: mcp.mcp_id, allowed_tools: ['*'] }])
  }

  function setAllowedTools(allowedTools: string[]) {
    if (!selectedMcp) return
    onChange(bindings.map((item) => item.mcp_id === selectedMcp ? { ...item, allowed_tools: allowedTools } : item))
  }

  function toggleTool(name: string) {
    if (selectedTools.includes('*')) {
      setAllowedTools(tools.map((tool) => tool.name).filter((toolName) => toolName !== name))
      return
    }
    setAllowedTools(selectedTools.includes(name)
      ? selectedTools.filter((item) => item !== name)
      : [...selectedTools, name])
  }

  function toggleAll() {
    setAllowedTools(selectedTools.includes('*') ? [] : ['*'])
  }

  function closeToolSelector() {
    setSelectedMcp(null)
    setToolKeyword('')
  }

  return <div className="space-y-4">
    <div className="space-y-2">
      <label htmlFor="mcp-search" className="text-sm font-medium">搜索 MCP</label>
      <div className="relative">
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" aria-hidden="true" />
        <Input id="mcp-search" className="pl-9" aria-label="搜索 MCP 名称、namespace 或描述" placeholder="搜索 MCP 名称、namespace 或描述" value={mcpKeyword} onChange={(event) => setMcpKeyword(event.target.value)} />
      </div>
    </div>

    {mcpState === 'loading' && <p role="status" className="rounded-md border border-dashed p-4 text-sm text-muted-foreground">正在加载 MCP…</p>}
    {mcpState === 'error' && <div role="alert" className="flex items-center justify-between gap-3 rounded-md border border-destructive/40 p-4 text-sm text-destructive"><span>MCP 列表加载失败，请重试。</span><Button type="button" variant="outline" size="sm" onClick={() => setReloadMcpList((value) => value + 1)}>重试</Button></div>}
    {mcpState === 'ready' && <div className="max-h-80 space-y-2 overflow-y-auto pr-1" aria-label="MCP 列表">
      {filteredOptions.map((mcp) => {
        const isSelected = bindings.some((item) => item.mcp_id === mcp.mcp_id)
        const isAvailable = mcp.enabled !== false
        return <div key={mcp.mcp_id} className={`flex items-center gap-3 rounded-md border p-3 transition-colors ${isSelected ? 'border-primary bg-primary/5' : 'hover:bg-muted/40'} ${!isAvailable ? 'opacity-60' : ''}`}>
          <input id={`mcp-${mcp.mcp_id}`} type="checkbox" className="h-4 w-4 shrink-0 cursor-pointer accent-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring" checked={isSelected} disabled={!isAvailable} onChange={() => toggleMcp(mcp)} />
          <label htmlFor={`mcp-${mcp.mcp_id}`} className="min-w-0 flex-1 cursor-pointer text-sm">
            <span className="block truncate font-medium">{mcp.name}</span>
            <span className="block truncate text-xs text-muted-foreground">{mcp.tool_namespace}{mcp.description ? ` · ${mcp.description}` : ''}</span>
          </label>
          {!isAvailable && <span className="text-xs text-muted-foreground">不可用</span>}
          {isAvailable && <Button type="button" variant="ghost" size="sm" className="shrink-0" aria-label={`配置 ${mcp.name} 的工具`} onClick={() => openToolSelector(mcp.mcp_id)}><Settings2 className="mr-1 h-4 w-4" />工具</Button>}
        </div>
      })}
      {!filteredOptions.length && <p className="rounded-md border border-dashed p-4 text-sm text-muted-foreground">没有匹配的 MCP。</p>}
    </div>}
    {mcpState === 'ready' && !options.length && <p className="rounded-md border border-dashed p-4 text-sm text-muted-foreground">暂无 MCP 配置。</p>}

    <Dialog open={selectedMcp !== null} onOpenChange={(open) => { if (!open) closeToolSelector() }}>
      <DialogContent className="flex max-h-[min(720px,calc(100dvh-2rem))] flex-col gap-0 p-0 sm:w-[calc(100%-2rem)]">
        <DialogHeader className="shrink-0 border-b px-6 py-5 pr-14">
          <DialogTitle>配置 {options.find((mcp) => mcp.mcp_id === selectedMcp)?.name ?? 'MCP'} 工具</DialogTitle>
          <DialogDescription>选择要暴露给 Agent 的工具。列表使用 MCP 的原始工具名，保存时不会带 namespace 前缀。</DialogDescription>
        </DialogHeader>
        <div className="min-h-0 space-y-3 overflow-y-auto px-6 py-4">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" aria-hidden="true" />
            <Input aria-label="搜索 MCP 工具" placeholder="搜索工具名称或描述" className="pl-9" value={toolKeyword} onChange={(event) => setToolKeyword(event.target.value)} />
          </div>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-sm text-muted-foreground">已选择 {selectedToolCount} / {tools.length} 个工具</span>
            <div className="flex items-center gap-2">
              {selectedMcp && <Button type="button" variant="ghost" size="sm" onClick={() => void discover(selectedMcp, true)} disabled={toolState === 'loading'}>{toolState === 'loading' ? <LoaderCircle className="mr-1 h-4 w-4 animate-spin" /> : <RefreshCw className="mr-1 h-4 w-4" />}重新发现</Button>}
              <Button type="button" variant="outline" size="sm" onClick={toggleAll} disabled={!tools.length}>{selectedTools.includes('*') ? '取消全选' : '全选'}</Button>
            </div>
          </div>
          {toolState === 'loading' && <p role="status" className="py-8 text-center text-sm text-muted-foreground">正在发现工具…</p>}
          {toolState === 'error' && <p role="alert" className="py-8 text-center text-sm text-destructive">MCP 工具发现失败，请重试。</p>}
          {toolState === 'ready' && <div className="max-h-[min(420px,50dvh)] space-y-2 overflow-y-auto pr-1">
            {filteredTools.map((tool) => <label key={tool.name} className="flex min-h-11 cursor-pointer items-start gap-3 rounded-md border p-3 text-sm hover:bg-muted/40">
              <input type="checkbox" className="mt-0.5 h-4 w-4 shrink-0 accent-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring" checked={selectedTools.includes('*') || selectedTools.includes(tool.name)} onChange={() => toggleTool(tool.name)} />
              <span className="min-w-0"><span className="block break-words font-medium">{tool.name}</span>{tool.description && <span className="mt-1 block break-words text-xs text-muted-foreground">{tool.description}</span>}</span>
            </label>)}
            {!filteredTools.length && <p className="py-8 text-center text-sm text-muted-foreground">没有匹配的工具。</p>}
          </div>}
          {toolState === 'ready' && !tools.length && <p className="py-8 text-center text-sm text-muted-foreground">该 MCP 暂未发现工具。</p>}
          {toolState === 'ready' && <Badge tone="info">{selectedTools.includes('*') ? '全部工具' : selectedTools.length ? `${selectedTools.length} 个工具` : '不暴露工具'}</Badge>}
        </div>
        <div className="shrink-0 border-t px-6 py-4 text-right">
          <DialogClose asChild><Button type="button" variant="outline">完成</Button></DialogClose>
        </div>
      </DialogContent>
    </Dialog>
  </div>
}
