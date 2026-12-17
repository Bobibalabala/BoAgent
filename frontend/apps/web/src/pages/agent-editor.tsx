import { ArrowLeft, LoaderCircle, Save, Search, X } from 'lucide-react'
import { useEffect, useMemo, useRef, useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import { useNavigate, useParams } from 'react-router-dom'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Switch } from '@/components/ui/switch'
import { Textarea } from '@/components/ui/textarea'
import { Toast } from '@/components/ui/toast'
import { agentResourceService, agentService } from '@/features/agents/services'
import { agentToValues, isAgentDirty, toAgentMutation, updateChatRoleOption } from '@/features/agents/stores'
import type { Agent, AgentModelConfig, AgentType, AgentValues, ModelOption, ResourceKind, ResourceOption } from '@/features/agents/types'
import { AgentToolPicker } from '@/features/agents/components/AgentToolPicker'
import { AgentMcpPicker } from '@/features/agents/components/AgentMcpPicker'
import { AgentStatusBadge } from '@/features/agents/components/AgentStatusBadge'
import { DebugPanel } from '@/features/agents/components/DebugPanel'
import { VersionPanel } from '@/features/agents/components/VersionPanel'
import { useSectionSpy } from '@/hooks/useSectionSpy'
import { useAuthStore } from '@/shared/stores/auth'

interface SectionProps { id: string; index: number; title: string; description: string; children: ReactNode }

function Section({ id, index, title, description, children }: SectionProps) {
  const number = String(index + 1).padStart(2, '0')
  return (
    <section id={id} className="agent-section min-w-0 scroll-mt-24 rounded-lg border bg-card">
      <div className="agent-section__head">
        <span aria-hidden="true" className="agent-section__index">{number}</span>
        <div className="min-w-0 flex-1">
          <h2 className="agent-section__title">{title}</h2>
          <p className="agent-section__desc">{description}</p>
        </div>
        <span aria-hidden="true" className="agent-section__rule" />
      </div>
      <div className="agent-section__body">{children}</div>
    </section>
  )
}

const SECTIONS: Array<[string, string]> = [
  ['basic', '基本信息'],
  ['type', 'Agent 类型'],
  ['model', '模型'],
  ['prompt', '系统提示词'],
  ['config', 'Agent 参数'],
  ['tools', '工具'],
  ['mcp', 'MCP'],
  ['skills', 'Skill'],
]

function matchesKeyword(value: string, keyword: string) {
  return value.toLowerCase().includes(keyword.trim().toLowerCase())
}

interface ResourcePickerProps { kind: ResourceKind; selected: string[]; token: string; onChange: (ids: string[]) => void }

function ResourcePicker({ kind, selected, token, onChange }: ResourcePickerProps) {
  const [options, setOptions] = useState<ResourceOption[]>([])
  const [state, setState] = useState<'loading' | 'ready' | 'error'>('loading')
  const [keyword, setKeyword] = useState('')
  useEffect(() => {
    let active = true
    void agentResourceService.list(kind, token).then((items) => { if (active) { setOptions(items); setState('ready') } }).catch(() => { if (active) setState('error') })
    return () => { active = false }
  }, [kind, token])
  function toggle(id: string) { onChange(selected.includes(id) ? selected.filter((item) => item !== id) : [...selected, id]) }
  const filteredOptions = keyword.trim() ? options.filter((option) => matchesKeyword(`${option.name} ${option.description ?? ''}`, keyword)) : options
  return <div className="space-y-3"><div className="flex items-center justify-between text-sm"><span>已选择 {selected.length} 个</span>{kind === 'tool' && <span className="text-xs text-muted-foreground">仅可绑定可用工具</span>}</div><div className="relative"><Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" aria-hidden="true" /><Input aria-label="搜索 Skill" className="pl-9" placeholder="搜索 Skill 名称或描述" value={keyword} onChange={(event) => setKeyword(event.target.value)} /></div>{selected.length > 0 && <div className="flex flex-wrap gap-2">{selected.map((id) => { const option = options.find((item) => item.id === id); const unavailable = !option; return <button key={id} type="button" className={`inline-flex items-center gap-1 rounded-md border px-2 py-1 text-xs hover:bg-accent ${unavailable ? 'border-amber-500/40 bg-amber-500/10 text-amber-700 dark:text-amber-300' : 'bg-muted'}`} onClick={() => toggle(id)}>{option?.name ?? id}{unavailable && '（当前不可用）'}<X className="h-3 w-3" /></button> })}</div>}{state === 'loading' && <p className="text-sm text-muted-foreground">正在加载资源…</p>}{state === 'error' && <p role="alert" className="text-sm text-muted-foreground">资源目录暂不可用</p>}{state === 'ready' && !options.length && <p className="rounded-md border border-dashed p-4 text-sm text-muted-foreground">暂无可用资源。资源目录接入后可在这里选择。</p>}{state === 'ready' && options.length > 0 && !filteredOptions.length && <p className="rounded-md border border-dashed p-4 text-sm text-muted-foreground">没有匹配的 Skill。</p>}{filteredOptions.map((option) => <label key={option.id} className="flex cursor-pointer items-center gap-2 rounded-md border p-3 text-sm hover:bg-muted/40"><input type="checkbox" checked={selected.includes(option.id)} onChange={() => toggle(option.id)} /><span className="min-w-0"><span className="block min-w-0 break-words font-medium">{option.name}</span>{option.description && <span className="break-words text-xs text-muted-foreground">{option.description}</span>}</span></label>)}</div>
}

const inputClass = 'mt-2 flex h-9 w-full rounded-md border border-input bg-transparent px-3 text-sm focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring'

function modelDisplayName(model: ModelOption) {
  return model.model_alias?.trim() || model.model_name
}


export function AgentEditorPage() {
  const { agentId } = useParams<{ agentId: string }>()
  const token = useAuthStore((state) => state.accessToken)
  const navigate = useNavigate()
  const isCreate = !agentId
  const [agent, setAgent] = useState<Agent | null>(null)
  const [values, setValues] = useState<AgentValues>(agentToValues())
  const [savedValues, setSavedValues] = useState<AgentValues>(agentToValues())
  const [models, setModels] = useState<ModelOption[]>([])
  const [imageModels, setImageModels] = useState<ModelOption[]>([])
  const [modelError, setModelError] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(!isCreate)
  const [isSaving, setIsSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<{ message: string; tone: 'success' | 'error' } | null>(null)
  const isDirty = useMemo(() => isAgentDirty(values, savedValues), [savedValues, values])
  const canSave = Boolean(token) && !isSaving && isDirty && Boolean(values.name.trim()) && Boolean(values.model_config.models?.chat?.model_id)
  const formRef = useRef<HTMLFormElement | null>(null)
  const [scrollRoot, setScrollRoot] = useState<HTMLElement | null>(null)
  const sectionIds = useMemo(() => SECTIONS.map(([id]) => id), [])
  const activeSection = useSectionSpy(sectionIds, scrollRoot)
  const chatModelConfig = values.model_config.models?.chat?.config ?? {}
  const chatModelId = values.model_config.models?.chat?.model_id ?? ''
  const imageGenerationConfig = values.model_config.models?.image_generation?.config
  const imageEditingConfig = values.model_config.models?.image_editing?.config
  const imageGenerationModels = useMemo(
    () => imageModels.filter((model) => model.confirmed_capabilities?.operations.some((operation) => operation.name === 'image_generation')),
    [imageModels],
  )
  const imageEditingModels = useMemo(
    () => imageModels.filter((model) => model.confirmed_capabilities?.operations.some((operation) => operation.name === 'image_editing')),
    [imageModels],
  )

  useEffect(() => {
    setScrollRoot(formRef.current)
  }, [isLoading])

  useEffect(() => {
    if (!token) return
    void agentService.listModels(token).then((result) => {
      setModels(result.items.filter((model) => model.enabled && model.model_kind === 'chat'))
      setImageModels(result.items.filter((model) => model.enabled && model.model_kind === 'image'))
    }).catch((caught) => setModelError(caught instanceof Error ? caught.message : '模型列表加载失败'))
  }, [token])
  useEffect(() => {
    if (!token || isCreate || !agentId) return
    void agentService.get(agentId, token).then((result) => { setAgent(result); const next = agentToValues(result); setValues(next); setSavedValues(next) }).catch((caught) => setError(caught instanceof Error ? caught.message : '无法加载 Agent')).finally(() => setIsLoading(false))
  }, [agentId, isCreate, token])
  useEffect(() => { const handleBeforeUnload = (event: BeforeUnloadEvent) => { if (isDirty) { event.preventDefault(); event.returnValue = '' } }; window.addEventListener('beforeunload', handleBeforeUnload); return () => window.removeEventListener('beforeunload', handleBeforeUnload) }, [isDirty])

  function update<Key extends keyof AgentValues>(key: Key, value: AgentValues[Key]) { setValues((current) => ({ ...current, [key]: value })) }
  function updateModel<Key extends keyof AgentModelConfig>(key: Key, value: AgentModelConfig[Key]) {
    update('model_config', updateChatRoleOption(values.model_config, key, value))
  }
  function updateChatModel(modelId: string) {
    update('model_config', {
      ...values.model_config,
      models: {
        ...values.model_config.models,
        chat: {
          model_id: modelId,
          config: chatModelConfig,
        },
      },
    })
  }
  function updateImageModel(modelId: string) {
    const roles = values.model_config.models
    update('model_config', {
      ...values.model_config,
      models: {
        ...roles,
        chat: roles?.chat ?? { model_id: '', config: {} },
        image_generation: modelId
          ? {
              model_id: modelId,
              config: roles?.image_generation?.config ?? { size: '1024x1024', quality: 'standard' },
            }
          : undefined,
      },
    })
  }

  function updateImageEditingModel(modelId: string) {
    const roles = values.model_config.models
    update('model_config', {
      ...values.model_config,
      models: {
        ...roles,
        chat: roles?.chat ?? { model_id: '', config: {} },
        image_editing: modelId
          ? { model_id: modelId, config: roles?.image_editing?.config ?? { size: '1024x1024', quality: 'standard' } }
          : undefined,
      },
    })
  }

  function updateImageGenerationConfig(config: { size?: string; quality?: string }) {
    const roles = values.model_config.models
    const imageRole = roles?.image_generation
    if (!imageRole) return
    update('model_config', {
      ...values.model_config,
      models: {
        ...roles,
        image_generation: {
          ...imageRole,
          config: { ...imageRole.config, ...config },
        },
      },
    })
  }

  function updateImageEditingConfig(config: { size?: string; quality?: string }) {
    const roles = values.model_config.models
    const imageRole = roles?.image_editing
    if (!imageRole) return
    update('model_config', {
      ...values.model_config,
      models: {
        ...roles,
        image_editing: {
          ...imageRole,
          config: { ...imageRole.config, ...config },
        },
      },
    })
  }
  function updatePrompt(value: string) { update('prompt', { ...values.prompt, system: value || null }) }
  function updateAgent<Key extends keyof AgentValues['agent_config']>(key: Key, value: AgentValues['agent_config'][Key] | undefined) { update('agent_config', { ...values.agent_config, [key]: value }) }
  function numberValue(value: string, integer = false) { if (!value.trim()) return undefined; const parsed = integer ? Number.parseInt(value, 10) : Number.parseFloat(value); return Number.isFinite(parsed) ? parsed : undefined }
  function leave() { if (!isDirty || window.confirm('当前有未保存的更改，确定离开吗？')) navigate('/agents') }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError(null)
    if (!values.name.trim()) { setError('请输入 Agent 名称'); return }
    if (!values.model_config.models?.chat?.model_id) { setError('请选择聊天模型'); return }
    if (!token) return
    setIsSaving(true)
    try { const payload = toAgentMutation(values); const result = isCreate ? await agentService.create(payload, token) : await agentService.update(agentId as string, payload, token); const saved = agentToValues(result); setAgent(result); setValues(saved); setSavedValues(saved); if (isCreate) navigate(`/agents/${result.agent_id}`, { replace: true }) } catch (caught) { setError(caught instanceof Error ? caught.message : '保存失败，请稍后重试') } finally { setIsSaving(false) }
  }

  async function refreshAgent(agentIdValue: string) {
    if (!token) return
    const result = await agentService.get(agentIdValue, token)
    setAgent(result)
    const next = agentToValues(result)
    setValues(next)
    setSavedValues(next)
  }

  function handleVersionNotice(message: string, tone: 'success' | 'error' = 'error') {
    setNotice({ message, tone })
  }

  if (isLoading) return <div className="py-16 text-center text-sm text-muted-foreground">正在加载 Agent…</div>
  return <section className="agent-editor mx-auto flex min-h-0 w-full max-w-[1420px] min-w-0 flex-col gap-4 lg:h-full"><header className="agent-editor__header sticky top-0 z-10 -mx-4 flex shrink-0 flex-wrap items-center justify-between gap-3 border-b bg-background/95 px-4 py-3 backdrop-blur"><div className="flex items-center gap-3"><Button variant="ghost" size="icon" aria-label="返回 Agent 列表" onClick={leave}><ArrowLeft /></Button><div className="flex min-w-0 items-center gap-2"><h1 className="mr-3 truncate text-2xl font-semibold tracking-tight sm:text-3xl">{isCreate ? '创建 Agent' : values.name || '编辑 Agent'}</h1>{agent && <AgentStatusBadge className="shrink-0 scale-90 origin-left text-[11px]" status={agent.status} draftLabel="待发布" />}<span className="shrink-0 text-xs text-muted-foreground">{isDirty ? '有未保存更改' : '已保存'}</span></div></div><div className="flex items-center gap-2">{agent && <VersionPanel agentId={agent.agent_id} token={token ?? ''} status={agent.status} draftName={values.name} currentVersionId={agent.published_version} onChanged={refreshAgent} onError={(message) => handleVersionNotice(message, 'error')} onSuccess={(message) => handleVersionNotice(message, 'success')} />}<Button type="submit" form="agent-editor" size="sm" disabled={!canSave}>{isSaving ? <LoaderCircle className="animate-spin" /> : <Save />}{isSaving ? '保存中…' : '保存'}</Button></div></header>{error && <p role="alert" className="shrink-0 rounded-md border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">{error}</p>}<div className="agent-editor__workspace min-h-0 min-w-0 flex-1 overflow-hidden grid grid-rows-[minmax(0,1fr)_minmax(360px,1fr)] items-stretch gap-4 lg:grid-cols-[minmax(0,1.15fr)_minmax(0,0.85fr)] lg:grid-rows-1"><div className="min-h-0 min-w-0 overflow-hidden lg:h-full"><div className="grid h-full min-h-0 min-w-0 gap-3 lg:grid-cols-[156px_minmax(0,1fr)]"><nav className="hidden min-w-0 space-y-1 lg:sticky lg:top-20 lg:block lg:self-start" aria-label="Agent 配置导航">{SECTIONS.map(([id, label], index) => <a key={id} className={`agent-nav__item${activeSection === id ? ' is-active' : ''}`} aria-current={activeSection === id ? 'location' : undefined} href={`#${id}`}><span aria-hidden="true" className="agent-nav__index">{String(index + 1).padStart(2, '0')}</span><span>{label}</span></a>)}</nav><form ref={formRef} id="agent-editor" className="min-h-0 min-w-0 space-y-5 overflow-y-auto overflow-x-hidden pr-1" onSubmit={(event) => void handleSubmit(event)}><Section id="basic" index={0} title="基本信息" description="Agent 的名称和用途说明"><div className="space-y-4"><label className="block space-y-2 text-sm font-medium">名称 *<Input maxLength={100} value={values.name} onChange={(event) => update('name', event.target.value)} /></label><label className="block space-y-2 text-sm font-medium">描述<Textarea maxLength={500} value={values.description} onChange={(event) => update('description', event.target.value)} /></label></div></Section><Section id="type" index={1} title="Agent 类型" description="选择 Agent 的行为模式"><div className="grid gap-3 sm:grid-cols-2">{(['react', 'planning'] as AgentType[]).map((type) => <label key={type} className={`cursor-pointer rounded-lg border p-4 ${values.agent_type === type ? 'border-primary bg-primary/10' : 'hover:bg-muted/40'}`}><input className="sr-only" type="radio" name="agent_type" value={type} checked={values.agent_type === type} onChange={() => update('agent_type', type)} /><span className="font-medium">{type === 'react' ? 'ReAct Agent' : 'Planning Agent'}</span><span className="mt-1 block text-xs text-muted-foreground">{type === 'react' ? '根据任务逐步思考并按需调用工具。' : '先制定执行计划，再分阶段完成任务。'}</span></label>)}</div></Section><Section id="model" index={2} title="模型" description="从模型目录选择一个可用的对话模型">{modelError && <p role="alert" className="mb-3 text-sm text-destructive">{modelError}</p>}{!modelError && !models.length && <p className="mb-3 rounded-md border border-dashed p-4 text-sm text-muted-foreground">暂无可用的对话模型，请先在模型管理中启用模型。</p>}<div className="space-y-4 rounded-lg border bg-muted/20 p-4"><div><h3 className="font-medium">Chat 模型</h3><p className="mt-1 text-xs text-muted-foreground">用于对话、推理和工具调用的必选模型。</p></div><label className="block text-sm font-medium">Chat 模型 *<select className={inputClass} value={chatModelId} required onChange={(event) => updateChatModel(event.target.value)}><option value="">请选择 Chat 模型</option>{models.map((model) => <option key={model.model_id} value={model.model_id}>{modelDisplayName(model)}</option>)}</select></label><div><h4 className="text-sm font-medium">Chat 模型配置</h4><p className="mt-1 text-xs text-muted-foreground">这些参数只影响 Chat 模型。</p></div><div className="grid gap-4 sm:grid-cols-2"><label className="text-sm font-medium">Temperature<Input type="number" min="0" step="0.1" value={chatModelConfig.temperature ?? ''} onChange={(event) => updateModel('temperature', numberValue(event.target.value))} /></label><label className="text-sm font-medium">Top P<Input type="number" min="0" max="1" step="0.05" value={chatModelConfig.top_p ?? ''} onChange={(event) => updateModel('top_p', numberValue(event.target.value))} /></label><label className="text-sm font-medium">最大输出 Token<Input type="number" min="1" step="1" value={chatModelConfig.max_tokens ?? ''} onChange={(event) => updateModel('max_tokens', numberValue(event.target.value, true))} /></label><label className="text-sm font-medium">请求超时（秒）<Input type="number" min="1" step="1" value={chatModelConfig.timeout ?? ''} onChange={(event) => updateModel('timeout', numberValue(event.target.value))} /></label><label className="text-sm font-medium">最大重试次数<Input type="number" min="0" step="1" value={chatModelConfig.retry_policy?.max_retries ?? ''} onChange={(event) => updateModel('retry_policy', { ...chatModelConfig.retry_policy, max_retries: numberValue(event.target.value, true) })} /></label></div><label className="mt-4 flex items-center justify-between rounded-md border p-3 text-sm"><span><span className="block font-medium">启用 Thinking</span><span className="text-xs text-muted-foreground">使用模型的深度思考能力</span></span><Switch aria-label="启用 Thinking" checked={chatModelConfig.thinking?.enabled ?? false} onCheckedChange={(checked) => updateModel('thinking', { ...chatModelConfig.thinking, enabled: checked })} /></label><label className="mt-4 block text-sm font-medium">Thinking 强度<select className={inputClass} disabled={!chatModelConfig.thinking?.enabled} value={chatModelConfig.thinking?.effort ?? ''} onChange={(event) => updateModel('thinking', { ...chatModelConfig.thinking, effort: event.target.value ? event.target.value as 'low' | 'medium' | 'high' : undefined })}><option value="">默认</option><option value="low">低</option><option value="medium">中</option><option value="high">高</option></select></label></div><div className="space-y-4 rounded-lg border bg-muted/20 p-4"><div><h3 className="font-medium">生图模型</h3><p className="mt-1 text-xs text-muted-foreground">可选。选择后才会显示生图参数。</p></div><label className="block text-sm font-medium">生图模型（可选）<select aria-label="生图模型" className={inputClass} value={values.model_config.models?.image_generation?.model_id ?? ''} onChange={(event) => updateImageModel(event.target.value)}><option value="">不启用生图</option>{imageGenerationModels.map((model) => <option key={model.model_id} value={model.model_id}>{modelDisplayName(model)}</option>)}</select></label>{values.model_config.models?.image_generation?.model_id && <div className="grid gap-4 border-t pt-4 sm:grid-cols-2"><label className="block text-sm font-medium">图片尺寸<Input className="mt-2" value={imageGenerationConfig?.size ?? '1024x1024'} onChange={(event) => updateImageGenerationConfig({ size: event.target.value })} /></label><label className="block text-sm font-medium">图片质量<select className={`${inputClass} !h-10`} value={imageGenerationConfig?.quality ?? 'standard'} onChange={(event) => updateImageGenerationConfig({ quality: event.target.value })}><option value="standard">standard</option><option value="hd">hd</option></select></label></div>}</div><div className="space-y-4 rounded-lg border bg-muted/20 p-4"><div><h3 className="font-medium">修图模型</h3><p className="mt-1 text-xs text-muted-foreground">可选。选择后 Agent 才能调用图片编辑工具。</p></div><label className="block text-sm font-medium">修图模型（可选）<select aria-label="修图模型" className={inputClass} value={values.model_config.models?.image_editing?.model_id ?? ''} onChange={(event) => updateImageEditingModel(event.target.value)}><option value="">不启用修图</option>{imageEditingModels.map((model) => <option key={model.model_id} value={model.model_id}>{modelDisplayName(model)}</option>)}</select></label>{values.model_config.models?.image_editing?.model_id && <div className="grid gap-4 border-t pt-4 sm:grid-cols-2"><label className="block text-sm font-medium">图片尺寸<Input className="mt-2" value={imageEditingConfig?.size ?? '1024x1024'} onChange={(event) => updateImageEditingConfig({ size: event.target.value })} /></label><label className="block text-sm font-medium">图片质量<select className={`${inputClass} !h-10`} value={imageEditingConfig?.quality ?? 'standard'} onChange={(event) => updateImageEditingConfig({ quality: event.target.value })}><option value="standard">standard</option><option value="hd">hd</option></select></label></div>}</div></Section><Section id="prompt" index={3} title="系统提示词" description="定义 Agent 的角色、行为和回答边界"><Textarea aria-label="系统提示词" className="min-h-56" maxLength={20000} value={values.prompt.system ?? ''} onChange={(event) => updatePrompt(event.target.value)} /><p className="mt-1 text-right text-xs text-muted-foreground">{(values.prompt.system ?? '').length} / 20,000</p></Section><Section id="config" index={4} title="Agent 参数" description="配置 Agent 的执行行为"><label className="block max-w-xs text-sm font-medium">最大迭代次数<Input className="mt-2 max-w-40" type="number" min="1" max="100" step="1" value={values.agent_config.max_iterations ?? ''} onChange={(event) => updateAgent('max_iterations', numberValue(event.target.value, true))} /></label><label className="block max-w-xs text-sm font-medium">上下文历史轮数<Input className="mt-2 max-w-40" type="number" min="0" max="50" step="1" value={values.agent_config.context?.history_turns ?? 10} onChange={(event) => updateAgent('context', { ...values.agent_config.context, history_turns: numberValue(event.target.value, true) })} /></label><p className="mt-1 text-xs text-muted-foreground">每轮最多注入最近的已完成对话轮次，范围为 0 到 50。</p></Section><Section id="tools" index={5} title="工具" description="为 Agent 选择可以调用的工具"><AgentToolPicker selected={values.tool_ids} token={token ?? ''} onChange={(ids) => update('tool_ids', ids)} /></Section><Section id="mcp" index={6} title="MCP" description="连接外部 MCP 服务，为 Agent 提供额外能力"><AgentMcpPicker bindings={values.mcp_bindings} token={token ?? ''} onChange={(bindings) => update('mcp_bindings', bindings)} /></Section><Section id="skills" index={7} title="Skill" description="添加可复用的行为和知识能力"><ResourcePicker kind="skill" selected={values.skill_ids} token={token ?? ''} onChange={(ids) => update('skill_ids', ids)} /></Section></form></div></div><div className="min-h-0 min-w-0 lg:sticky lg:top-20 lg:h-full"><DebugPanel agentId={agent?.agent_id ?? (!isCreate ? agentId : undefined)} token={token} disabled={!agent && isCreate} isDirty={isDirty} /></div></div>{notice && <Toast message={notice.message} tone={notice.tone} onClose={() => setNotice(null)} />}</section>
}
