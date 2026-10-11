import { Search, X } from 'lucide-react'
import { useEffect, useState } from 'react'

import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { agentResourceService } from '@/features/agents/services'
import type { ResourceOption } from '@/features/agents/types'

interface AgentToolPickerProps {
  selected: string[]
  token: string
  onChange: (ids: string[]) => void
}

const PAGE_SIZE = 50

export function AgentToolPicker({ selected, token, onChange }: AgentToolPickerProps) {
  const [keyword, setKeyword] = useState('')
  const [options, setOptions] = useState<ResourceOption[]>([])
  const [total, setTotal] = useState(0)
  const [state, setState] = useState<'loading' | 'ready' | 'error'>('loading')

  useEffect(() => {
    let active = true
    setState('loading')
    void agentResourceService.searchTools({ keyword, page: 1, page_size: PAGE_SIZE }, token)
      .then((result) => {
        if (!active) return
        setOptions(result.items)
        setTotal(result.total)
        setState('ready')
      })
      .catch(() => {
        if (active) setState('error')
      })
    return () => { active = false }
  }, [keyword, token])

  function toggle(tool: ResourceOption) {
    const isSelected = selected.includes(tool.id)
    if (!isSelected && tool.available === false) return
    onChange(isSelected ? selected.filter((id) => id !== tool.id) : [...selected, tool.id])
  }

  const visibleIds = new Set(options.map((option) => option.id))
  const unavailableSelected = keyword.trim()
    ? options.filter((option) => selected.includes(option.id) && option.available === false).map((option) => option.id)
    : selected.filter((id) => !visibleIds.has(id)).concat(
      options.filter((option) => selected.includes(option.id) && option.available === false).map((option) => option.id),
    )

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
        <span>已绑定 {selected.length} 个工具</span>
        <span className="text-xs text-muted-foreground">共 {total} 个启用工具</span>
      </div>
      <div className="relative">
        <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" aria-hidden="true" />
        <Input aria-label="搜索工具" className="pl-9" placeholder="搜索工具名称或描述" value={keyword} onChange={(event) => setKeyword(event.target.value)} />
      </div>
      {unavailableSelected.length > 0 && (
        <div className="rounded-md border border-amber-500/40 bg-amber-500/10 p-3 text-sm">
          <p className="font-medium text-amber-800 dark:text-amber-200">已绑定工具当前不可用</p>
          <div className="mt-2 flex flex-wrap gap-2">
            {unavailableSelected.map((id) => (
              <button key={id} type="button" className="inline-flex items-center gap-1 rounded-md border border-amber-500/40 px-2 py-1 text-xs hover:bg-amber-500/20" onClick={() => onChange(selected.filter((item) => item !== id))}>
                {id}
                <X className="h-3 w-3" aria-hidden="true" />
                <span className="sr-only">解除绑定</span>
              </button>
            ))}
          </div>
        </div>
      )}
      {state === 'loading' && <p className="py-4 text-sm text-muted-foreground">正在搜索工具…</p>}
      {state === 'error' && <p role="alert" className="py-4 text-sm text-destructive">工具目录暂不可用，请稍后重试。</p>}
      {state === 'ready' && !options.length && <p className="rounded-md border border-dashed p-4 text-sm text-muted-foreground">没有匹配的启用工具。</p>}
      {options.length > 0 && (
        <div className="max-h-96 space-y-2 overflow-y-auto pr-1" aria-label="工具列表">
          {options.map((option) => {
            const isSelected = selected.includes(option.id)
            const isUnavailable = option.available === false
            return (
              <label key={option.id} className={`flex items-start gap-3 rounded-md border p-3 text-sm ${isUnavailable && !isSelected ? 'cursor-not-allowed opacity-70' : 'cursor-pointer hover:bg-muted/40'}`}>
                <input type="checkbox" className="mt-1 h-4 w-4" checked={isSelected} disabled={isUnavailable && !isSelected} onChange={() => toggle(option)} aria-label={`${isSelected ? '解除绑定' : '绑定'} ${option.name}`} />
                <span className="min-w-0 flex-1">
                  <span className="flex flex-wrap items-center gap-2 font-medium">
                    {option.name}
                    <Badge tone={isUnavailable ? 'warning' : 'info'}>{isUnavailable ? '实现不可用' : '可绑定'}</Badge>
                  </span>
                  {option.description && <span className="mt-1 block text-xs text-muted-foreground">{option.description}</span>}
                </span>
              </label>
            )
          })}
        </div>
      )}
    </div>
  )
}
