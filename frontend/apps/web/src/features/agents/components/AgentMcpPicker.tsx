import { Check, LoaderCircle, RefreshCw } from 'lucide-react'
import { useEffect, useState } from 'react'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { mcpService } from '@/features/mcps/services'
import type { McpBinding, McpTool } from '@/features/mcps/types'
import type { ResourceOption } from '@/features/agents/types'

interface AgentMcpPickerProps {
  bindings: McpBinding[]
  token: string
  onChange: (bindings: McpBinding[]) => void
}

export function AgentMcpPicker({ bindings, token, onChange }: AgentMcpPickerProps) {
  const [options, setOptions] = useState<ResourceOption[]>([])
  const [selectedMcp, setSelectedMcp] = useState<string | null>(null)
  const [tools, setTools] = useState<McpTool[]>([])
  const [state, setState] = useState<'idle' | 'loading' | 'ready' | 'error'>('idle')
  const [keyword, setKeyword] = useState('')

  useEffect(() => {
    let active = true
    void mcpService.list(token).then((result) => {
      if (active) setOptions(result.items.map((mcp) => ({ id: mcp.mcp_id, name: mcp.name, description: mcp.tool_namespace, available: mcp.enabled })))
    }).catch(() => { if (active) setOptions([]) })
    return () => { active = false }
  }, [token])

  const binding = selectedMcp ? bindings.find((item) => item.mcp_id === selectedMcp) : undefined
  const selectedTools = binding?.allowed_tools ?? []
  const filteredTools = tools.filter((tool) => `${tool.name} ${tool.description}`.toLowerCase().includes(keyword.toLowerCase()))

  async function discover(mcpId: string) {
    setSelectedMcp(mcpId)
    setState('loading')
    try {
      const result = await mcpService.discover(mcpId, token)
      setTools(result.tools)
      setState('ready')
    } catch {
      setTools([])
      setState('error')
    }
  }

  function selectMcp(mcpId: string) {
    if (!bindings.some((item) => item.mcp_id === mcpId)) onChange([...bindings, { mcp_id: mcpId, allowed_tools: ['*'] }])
    void discover(mcpId)
  }

  function setAllowedTools(allowedTools: string[]) {
    if (!selectedMcp) return
    onChange(bindings.map((item) => item.mcp_id === selectedMcp ? { ...item, allowed_tools: allowedTools } : item))
  }

  function toggleTool(name: string) {
    if (selectedTools.includes('*')) setAllowedTools([name])
    else setAllowedTools(selectedTools.includes(name) ? selectedTools.filter((item) => item !== name) : [...selectedTools, name])
  }

  function toggleAll() {
    setAllowedTools(selectedTools.includes('*') ? [] : ['*'])
  }

  return <div className="space-y-4"><div className="grid gap-2 sm:grid-cols-2">{options.map((option) => { const isSelected = bindings.some((item) => item.mcp_id === option.id); return <button key={option.id} type="button" className={`flex items-center justify-between rounded-md border p-3 text-left text-sm transition-colors ${selectedMcp === option.id ? 'border-primary bg-primary/10' : 'hover:bg-muted/40'} ${!option.available ? 'opacity-60' : ''}`} onClick={() => selectMcp(option.id)}><span><span className="block font-medium">{option.name}</span><span className="text-xs text-muted-foreground">{option.description}</span></span>{isSelected && <Check className="h-4 w-4 text-primary" />}</button> })}</div>{!options.length && <p className="rounded-md border border-dashed p-4 text-sm text-muted-foreground">暂无 MCP 配置。</p>}{selectedMcp && <div className="rounded-md border p-4"><div className="flex flex-wrap items-center justify-between gap-2"><div><p className="font-medium">工具选择</p><p className="text-xs text-muted-foreground">列表显示 MCP 原始工具名，提交时不会带 namespace 前缀。</p></div><Button type="button" variant="outline" size="sm" onClick={() => void discover(selectedMcp)} disabled={state === 'loading'}>{state === 'loading' ? <LoaderCircle className="animate-spin" /> : <RefreshCw />}重新发现</Button></div>{state === 'error' && <p role="alert" className="mt-3 text-sm text-destructive">MCP 工具发现失败，请检查连接配置。</p>}{state === 'loading' && <p className="mt-3 text-sm text-muted-foreground">正在实时发现工具…</p>}{state === 'ready' && <><div className="mt-3 flex items-center justify-between gap-2"><Input aria-label="搜索 MCP 工具" placeholder="搜索原始工具名" value={keyword} onChange={(event) => setKeyword(event.target.value)} /><Button type="button" variant="outline" size="sm" onClick={toggleAll}>{selectedTools.includes('*') ? '取消全选' : '全选'}</Button></div><div className="mt-3 max-h-64 space-y-2 overflow-y-auto">{filteredTools.map((tool) => <label key={tool.name} className="flex cursor-pointer items-start gap-2 rounded-md border p-3 text-sm"><input type="checkbox" className="mt-1" checked={selectedTools.includes('*') || selectedTools.includes(tool.name)} onChange={() => toggleTool(tool.name)} /><span><span className="font-medium">{tool.name}</span>{tool.description && <span className="mt-1 block text-xs text-muted-foreground">{tool.description}</span>}</span></label>)}{!filteredTools.length && <p className="text-sm text-muted-foreground">没有匹配的工具。</p>}</div><div className="mt-3 flex items-center gap-2"><Badge tone="info">{selectedTools.includes('*') ? '全部工具' : `${selectedTools.length} 个工具`}</Badge>{selectedTools.length === 0 && <span className="text-xs text-muted-foreground">空列表表示不暴露工具</span>}</div></>}</div>}</div>
}
