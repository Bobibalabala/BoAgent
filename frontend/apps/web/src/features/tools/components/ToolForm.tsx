import { useEffect, useMemo, useState } from 'react'
import { Plus, Trash2 } from 'lucide-react'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'

import type { HttpMethod, HttpParameterLocation, HttpParameterType, ResponseMode, Tool, ToolFormValues } from '../types'

interface ToolFormProps {
  tool?: Tool | null
  isSubmitting: boolean
  onSubmit: (values: ToolFormValues) => Promise<void>
  onCancel: () => void
}

interface ParameterRow {
  id: string
  name: string
  description: string
  type: HttpParameterType
  required: boolean
  default: string
  location: HttpParameterLocation
  mappingName: string
}

const methods: HttpMethod[] = ['GET', 'POST', 'PATCH', 'PUT', 'DELETE']
const parameterTypes: HttpParameterType[] = ['string', 'integer', 'number', 'boolean']
const locations: HttpParameterLocation[] = ['query', 'path', 'header', 'json']
const responseModes: ResponseMode[] = ['auto', 'json', 'text', 'bytes']
const selectClass = 'mt-2 flex h-9 w-full rounded-md border border-input bg-background px-3 text-sm focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring'

function rowsFromTool(tool?: Tool | null): ParameterRow[] {
  const parameters = tool?.config.parameters ?? []
  const mappings = tool?.config.parameter_mapping ?? {}
  return parameters.map((parameter, index) => ({
    id: `${tool?.tool_id ?? 'new'}-${index}-${parameter.name}`,
    name: parameter.name,
    description: parameter.description,
    type: parameter.type,
    required: parameter.required,
    default: parameter.default == null ? '' : String(parameter.default),
    location: mappings[parameter.name]?.location ?? (tool?.config.method === 'GET' ? 'query' : 'json'),
    mappingName: mappings[parameter.name]?.name ?? parameter.name,
  }))
}

export function ToolForm({ tool, isSubmitting, onSubmit, onCancel }: ToolFormProps) {
  const [name, setName] = useState(tool?.name ?? '')
  const [description, setDescription] = useState(tool?.description ?? '')
  const [url, setUrl] = useState(tool?.config.url ?? '')
  const [method, setMethod] = useState<HttpMethod>(tool?.config.method ?? 'GET')
  const [responseMode, setResponseMode] = useState<ResponseMode>(tool?.config.response_mode ?? 'auto')
  const [timeout, setTimeout] = useState(String(tool?.config.timeout ?? 30))
  const [headersText, setHeadersText] = useState(Object.entries(tool?.config.headers ?? {}).map(([key, value]) => `${key}: ${value}`).join('\n'))
  const [rows, setRows] = useState<ParameterRow[]>(rowsFromTool(tool))
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    setRows(rowsFromTool(tool))
  }, [tool])

  const duplicateNames = useMemo(() => rows.filter((row, index) => rows.some((other, otherIndex) => other.name && other.name === row.name && otherIndex !== index)).map((row) => row.name), [rows])

  function updateRow(index: number, patch: Partial<ParameterRow>) {
    setRows((current) => current.map((row, rowIndex) => rowIndex === index ? { ...row, ...patch } : row))
  }

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    const trimmedName = name.trim()
    const trimmedDescription = description.trim()
    if (!trimmedName || !trimmedDescription || !url.trim()) { setError('请填写工具名称、描述和 URL'); return }
    if (rows.some((row) => !row.name.trim() || !row.description.trim())) { setError('每个参数都需要名称和描述'); return }
    if (duplicateNames.length) { setError('参数名称不能重复'); return }
    const headers: Record<string, string> = {}
    for (const line of headersText.split('\n')) {
      const separator = line.indexOf(':')
      if (separator > 0) headers[line.slice(0, separator).trim()] = line.slice(separator + 1).trim()
    }
    const parameters = rows.map((row) => ({ name: row.name.trim(), description: row.description.trim(), type: row.type, required: row.required, ...(row.default ? { default: row.default } : {}) }))
    const parameterMapping = Object.fromEntries(rows.filter((row) => row.mappingName.trim()).map((row) => [row.name.trim(), { location: row.location, name: row.mappingName.trim() }]))
    await onSubmit({ name: trimmedName, description: trimmedDescription, config: { url: url.trim(), method, parameters, parameter_mapping: parameterMapping, headers, response_mode: responseMode, timeout: Number(timeout) || 30 } })
  }

  return <form className="space-y-5" onSubmit={(event) => void submit(event)}>
    {error && <p role="alert" className="rounded-md border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive">{error}</p>}
    <div className="grid gap-4 sm:grid-cols-2">
      <label className="text-sm font-medium">工具名称 / 模型调用名<Input className="mt-2" required value={name} onChange={(event) => setName(event.target.value)} /></label>
      <label className="text-sm font-medium">HTTP 方法<select className={selectClass} value={method} onChange={(event) => setMethod(event.target.value as HttpMethod)}>{methods.map((item) => <option key={item}>{item}</option>)}</select></label>
    </div>
    <label className="block text-sm font-medium">描述<Textarea className="mt-2" required value={description} onChange={(event) => setDescription(event.target.value)} /></label>
    <label className="block text-sm font-medium">请求 URL<Input className="mt-2" required type="url" value={url} onChange={(event) => setUrl(event.target.value)} placeholder="https://api.example.com/weather" /></label>
    <div className="space-y-3"><div className="flex items-center justify-between"><div><h3 className="text-sm font-medium">输入参数</h3><p className="text-xs text-muted-foreground">参数会同时生成 Agent 输入 Schema。</p></div><Button type="button" size="sm" variant="outline" disabled={rows.length >= 32} onClick={() => setRows((current) => [...current, { id: `new-${crypto.randomUUID()}`, name: '', description: '', type: 'string', required: true, default: '', location: method === 'GET' ? 'query' : 'json', mappingName: '' }])}><Plus />添加参数</Button></div>{rows.map((row, index) => <div key={row.id} className="space-y-3 rounded-md border p-3"><div className="grid gap-3 sm:grid-cols-[1fr_1fr_140px_auto]"><Input aria-label={`参数 ${index + 1} 名称`} placeholder="参数名" value={row.name} onChange={(event) => updateRow(index, { name: event.target.value })} /><Input aria-label={`参数 ${index + 1} 描述`} placeholder="参数描述" value={row.description} onChange={(event) => updateRow(index, { description: event.target.value })} /><select aria-label={`参数 ${index + 1} 类型`} className="h-9 rounded-md border border-input bg-background px-2 text-sm" value={row.type} onChange={(event) => updateRow(index, { type: event.target.value as HttpParameterType })}>{parameterTypes.map((item) => <option key={item}>{item}</option>)}</select><Button type="button" size="icon" variant="ghost" aria-label={`删除参数 ${index + 1}`} onClick={() => setRows((current) => current.filter((_, rowIndex) => rowIndex !== index))}><Trash2 /></Button></div><div className="grid gap-3 sm:grid-cols-3"><label className="text-xs text-muted-foreground">请求位置<select className={selectClass} value={row.location} onChange={(event) => updateRow(index, { location: event.target.value as HttpParameterLocation })}>{locations.map((item) => <option key={item}>{item}</option>)}</select></label><label className="text-xs text-muted-foreground">请求字段名<Input className="mt-2" value={row.mappingName} onChange={(event) => updateRow(index, { mappingName: event.target.value })} placeholder={row.name || 'city'} /></label><label className="flex items-center gap-2 pt-6 text-xs"><input type="checkbox" checked={row.required} onChange={(event) => updateRow(index, { required: event.target.checked })} />必填</label></div></div>)}{!rows.length && <p className="rounded-md border border-dashed p-4 text-center text-sm text-muted-foreground">无输入参数</p>}</div>
    <div className="grid gap-4 sm:grid-cols-2"><label className="text-sm font-medium">响应模式<select className={selectClass} value={responseMode} onChange={(event) => setResponseMode(event.target.value as ResponseMode)}>{responseModes.map((item) => <option key={item}>{item}</option>)}</select></label><label className="text-sm font-medium">超时（秒）<Input className="mt-2" type="number" min="1" max="120" step="1" value={timeout} onChange={(event) => setTimeout(event.target.value)} /></label></div>
    <label className="block text-sm font-medium">Headers <span className="font-normal text-muted-foreground">（每行一个：名称: 值）</span><Textarea className="mt-2 font-mono text-xs" value={headersText} onChange={(event) => setHeadersText(event.target.value)} placeholder="X-Workspace-ID: workspace-123" /></label>
    <div className="flex justify-end gap-2 border-t pt-4"><Button type="button" variant="ghost" onClick={onCancel}>取消</Button><Button type="submit" disabled={isSubmitting}>{isSubmitting ? '保存中…' : '保存工具'}</Button></div>
  </form>
}
