import { LoaderCircle, Save } from 'lucide-react'
import { useState } from 'react'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Switch } from '@/components/ui/switch'
import { Textarea } from '@/components/ui/textarea'

import type { AdminModel, ModelFormValues, ModelKind, ModelProvider } from '../types'

interface ModelFormProps {
  model?: AdminModel
  initialValues?: Partial<ModelFormValues>
  mode?: 'create' | 'edit' | 'duplicate'
  isSubmitting: boolean
  onSubmit: (values: ModelFormValues) => Promise<void>
  onEnabledChange?: (enabled: boolean) => Promise<void>
  onCancel: () => void
}

const providers: ModelProvider[] = ['openai', 'openai_compatible', 'anthropic', 'ollama', 'custom', 'google', 'xai']

export function ModelForm({ model, initialValues, mode = model ? 'edit' : 'create', isSubmitting, onSubmit, onEnabledChange, onCancel }: ModelFormProps) {
  const [values, setValues] = useState<ModelFormValues>({
    provider: (initialValues?.provider ?? model?.provider as ModelProvider) ?? 'openai_compatible',
    model_kind: (initialValues?.model_kind ?? model?.model_kind as ModelKind) ?? 'chat',
    base_url: initialValues?.base_url ?? model?.base_url ?? '',
    model_name: initialValues?.model_name ?? model?.model_name ?? '',
    model_alias: initialValues?.model_alias ?? model?.model_alias ?? '',
    description: initialValues?.description ?? model?.description ?? '',
    api_key: initialValues?.api_key ?? '',
    tags: initialValues?.tags ?? model?.tags ?? [],
  })
  const [tagInput, setTagInput] = useState('')
  const [enabled, setEnabled] = useState(model?.enabled ?? false)

  function update<Key extends keyof ModelFormValues>(key: Key, value: ModelFormValues[Key]) {
    setValues((current) => ({ ...current, [key]: value }))
  }

  function addTag() {
    const tag = tagInput.trim()
    if (tag && !values.tags.includes(tag)) update('tags', [...values.tags, tag])
    setTagInput('')
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    await onSubmit({ ...values, base_url: values.base_url?.trim() || undefined, tags: values.tags, api_key: values.api_key })
  }

  return (
    <form className="space-y-5" onSubmit={handleSubmit}>
      <div className="grid gap-4 sm:grid-cols-2">
        <label className="space-y-2 text-sm font-medium">
          供应商
          <select
            className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 text-sm focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
            value={values.provider}
            onChange={(event) => update('provider', event.target.value as ModelProvider)}
          >
            {providers.map((provider) => <option key={provider} value={provider}>{provider}</option>)}
          </select>
        </label>
        <label className="space-y-2 text-sm font-medium">
          模型类型
          <select
            className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 text-sm focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
            value={values.model_kind}
            onChange={(event) => update('model_kind', event.target.value as ModelKind)}
          >
            <option value="chat">对话</option>
            <option value="image">图像模型（生图 / 编辑）</option>
            <option value="embedding">向量</option>
          </select>
        </label>
      </div>
      <label className="block space-y-2 text-sm font-medium">
        Base URL {values.provider === 'openai_compatible' ? '(OpenAI-compatible 必填)' : '(可选；留空使用官方默认地址)'}
        <Input required={values.provider === 'openai_compatible'} type="url" value={values.base_url ?? ''} onChange={(event) => update('base_url', event.target.value)} />
      </label>
      <div className="grid gap-4 sm:grid-cols-2">
        <label className="space-y-2 text-sm font-medium">
          模型名称
          <Input required value={values.model_name} onChange={(event) => update('model_name', event.target.value)} />
        </label>
        <label className="space-y-2 text-sm font-medium">
          显示别名
          <Input required value={values.model_alias} onChange={(event) => update('model_alias', event.target.value)} />
        </label>
      </div>
      <label className="block space-y-2 text-sm font-medium">
        API Key {model && <span className="font-normal text-muted-foreground">（留空则保留当前密钥）</span>}
        {mode === 'duplicate' ? (
          <p className="rounded-md border bg-muted/30 px-3 py-2 text-sm text-muted-foreground">
            复制时由服务端沿用已配置密钥，无需重新输入。
          </p>
        ) : (
          <Input autoComplete="new-password" required={!model} type="password" value={values.api_key} onChange={(event) => update('api_key', event.target.value)} />
        )}
      </label>
      <label className="block space-y-2 text-sm font-medium">
        描述
        <Textarea maxLength={500} value={values.description} onChange={(event) => update('description', event.target.value)} />
      </label>
      <div className="space-y-2">
        <label className="text-sm font-medium">标签</label>
        <div className="flex gap-2">
          <Input value={tagInput} placeholder="输入后回车添加" onChange={(event) => setTagInput(event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter') { event.preventDefault(); addTag() } }} />
          <Button type="button" variant="outline" onClick={addTag}>添加</Button>
        </div>
        <div className="flex flex-wrap gap-2">{values.tags.map((tag) => <button key={tag} type="button" className="rounded-md border px-2 py-1 text-xs hover:bg-accent" onClick={() => update('tags', values.tags.filter((item) => item !== tag))}>{tag} ×</button>)}</div>
      </div>
      {mode === 'duplicate' && (
        <p className="rounded-md border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-sm text-amber-700 dark:text-amber-300">
          副本默认禁用，需要重新探测并确认能力后才能开放。
        </p>
      )}
      {model && mode !== 'duplicate' && (
        <label className="flex items-center justify-between rounded-md border p-3 text-sm">
          <span><span className="block font-medium">对普通用户开放</span><span className="text-xs text-muted-foreground">启用前需要确认文本能力</span></span>
          <Switch
            checked={enabled}
            onCheckedChange={async (checked) => {
              setEnabled(checked)
              await onEnabledChange?.(checked)
            }}
            aria-label="启用模型"
          />
        </label>
      )}
      <div className="flex justify-end gap-2 border-t pt-4">
        <Button type="button" variant="ghost" onClick={onCancel}>取消</Button>
        <Button type="submit" disabled={isSubmitting}>
          {isSubmitting ? <LoaderCircle className="animate-spin" /> : <Save />}
          {isSubmitting ? '保存中…' : '保存'}
        </Button>
      </div>
    </form>
  )
}
