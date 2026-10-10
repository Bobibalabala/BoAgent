import { Check, Clock3, Code2, LoaderCircle, Play, XCircle } from 'lucide-react'
import { useState } from 'react'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { toolService } from '@/features/tools/services'
import type { Tool, ToolTestResult } from '@/features/tools/types'

interface ToolTestPanelProps {
  tool: Tool
  token: string
}

function initialValue(type: string) {
  if (type === 'boolean') return false
  return ''
}

export function ToolTestPanel({ tool, token }: ToolTestPanelProps) {
  const parameters = tool.config.parameters ?? []
  const [values, setValues] = useState<Record<string, unknown>>(() => Object.fromEntries(parameters.map((parameter) => [parameter.name, initialValue(parameter.type)])))
  const [result, setResult] = useState<ToolTestResult | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [isRunning, setIsRunning] = useState(false)

  async function runTest() {
    setIsRunning(true)
    setError(null)
    setResult(null)
    try {
      const argumentsValue = Object.fromEntries(Object.entries(values).filter(([, value]) => value !== '' && value !== undefined))
      setResult(await toolService.test(tool.tool_id, { arguments: argumentsValue }, token))
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : '工具测试失败')
    } finally {
      setIsRunning(false)
    }
  }

  return <section className="space-y-3 border-t pt-4">
    <div className="flex items-center justify-between"><div><h3 className="text-sm font-semibold">测试工具</h3><p className="text-xs text-muted-foreground">使用已保存配置执行一次真实调用。</p></div><Button type="button" size="sm" disabled={isRunning || !tool.enabled || !tool.implementation_available} onClick={() => void runTest()}>{isRunning ? <LoaderCircle className="animate-spin" /> : <Play />}{isRunning ? '测试中…' : '运行测试'}</Button></div>
    {parameters.map((parameter) => <label key={parameter.name} className="block space-y-1 text-sm font-medium">{parameter.name}{parameter.required && ' *'}<span className="ml-2 text-xs font-normal text-muted-foreground">{parameter.description}</span>{parameter.type === 'boolean' ? <span className="flex items-center gap-2 text-sm"><input type="checkbox" checked={Boolean(values[parameter.name])} onChange={(event) => setValues((current) => ({ ...current, [parameter.name]: event.target.checked }))} />启用</span> : parameter.type === 'integer' || parameter.type === 'number' ? <Input type="number" step={parameter.type === 'integer' ? '1' : 'any'} required={parameter.required} value={String(values[parameter.name] ?? '')} onChange={(event) => setValues((current) => ({ ...current, [parameter.name]: event.target.value === '' ? '' : Number(event.target.value) }))} /> : <Input required={parameter.required} value={String(values[parameter.name] ?? '')} onChange={(event) => setValues((current) => ({ ...current, [parameter.name]: event.target.value }))} />}</label>)}
    {error && <p role="alert" className="rounded-md border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive">{error}</p>}
    {result && <div className={`space-y-2 rounded-md border p-3 ${result.success ? 'border-emerald-500/30 bg-emerald-500/5' : 'border-destructive/30 bg-destructive/5'}`}><div className="flex items-center gap-2 text-sm font-medium">{result.success ? <Check className="h-4 w-4 text-emerald-600" /> : <XCircle className="h-4 w-4 text-destructive" />}{result.success ? '测试成功' : result.error || '测试失败'}{result.status_code !== null && <Badge>HTTP {result.status_code}</Badge>}<span className="ml-auto inline-flex items-center gap-1 text-xs text-muted-foreground"><Clock3 className="h-3 w-3" />{result.duration_ms} ms</span></div>{result.truncated && <p className="text-xs text-amber-700 dark:text-amber-300">响应已截断</p>}<div className="relative"><Code2 className="absolute right-2 top-2 h-4 w-4 text-muted-foreground" /><Textarea aria-label="工具测试响应" readOnly className="min-h-24 resize-y font-mono text-xs" value={typeof result.response === 'string' ? result.response : JSON.stringify(result.response, null, 2) ?? ''} /></div></div>}
  </section>
}
