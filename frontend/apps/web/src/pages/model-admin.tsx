import { Copy, Eye, Image, LoaderCircle, Pencil, Plus, RefreshCw, Trash2, Type, WandSparkles } from 'lucide-react'
import { useEffect, useState } from 'react'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Switch } from '@/components/ui/switch'
import { ModelFilters } from '@/features/models/components/ModelFilters'
import { ModelForm } from '@/features/models/components/ModelForm'
import { ProbeResultPanel } from '@/features/models/components/ProbeResultPanel'
import { modelService } from '@/features/models/services'
import { useModelStore } from '@/features/models/stores'
import type { AdminModel, CapabilityOperation, ModelFormValues } from '@/features/models/types'
import { useAuthStore } from '@/shared/stores/auth'

function hasTextChat(model: AdminModel) {
  return model.confirmed_capabilities.operations.some((item) => item.name === 'chat' && item.input_modalities.includes('text'))
}

function hasVisionChat(model: AdminModel) {
  return model.confirmed_capabilities.operations.some((item) => item.name === 'chat' && item.input_modalities.includes('image'))
}
function hasImageGeneration(model: AdminModel) {
  return model.confirmed_capabilities.operations.some((item) => item.name === 'image_generation')
}

function hasImageEditing(model: AdminModel) {
  return model.confirmed_capabilities.operations.some((item) => item.name === 'image_editing')
}

export function ModelAdminPage() {
  const token = useAuthStore((state) => state.accessToken)
  const models = useModelStore((state) => state.adminModels)
  const filters = useModelStore((state) => state.filters)
  const isLoading = useModelStore((state) => state.isLoading)
  const error = useModelStore((state) => state.error)
  const fetchModels = useModelStore((state) => state.fetchAdminModels)
  const setFilters = useModelStore((state) => state.setFilters)
  const [editing, setEditing] = useState<AdminModel | null | undefined>(undefined)
  const [duplicating, setDuplicating] = useState<AdminModel | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)
  const [capabilityModel, setCapabilityModel] = useState<AdminModel | null>(null)
  const [probeModel, setProbeModel] = useState<AdminModel | null>(null)
  const [canUseText, setCanUseText] = useState(false)
  const [canUseVision, setCanUseVision] = useState(false)
  const [canGenerateImage, setCanGenerateImage] = useState(false)
  const [canEditImage, setCanEditImage] = useState(false)
  const [probingId, setProbingId] = useState<string | null>(null)

  useEffect(() => { if (token) void fetchModels(token) }, [fetchModels, filters.keyword, token])

  async function refresh() { if (token) await fetchModels(token) }
  async function handleSave(values: ModelFormValues) {
    if (!token) return
    setIsSubmitting(true); setActionError(null)
    try {
      if (editing) await modelService.update(editing.model_id, values, token)
      else await modelService.create(values, token)
      setEditing(undefined); await refresh()
    } catch (caught) { setActionError(caught instanceof Error ? caught.message : '保存失败') }
    finally { setIsSubmitting(false) }
  }
  async function handleDuplicate(values: ModelFormValues) {
    if (!token || !duplicating) return
    setIsSubmitting(true); setActionError(null)
    try {
      await modelService.duplicate(duplicating.model_id, values, token)
      setDuplicating(null); await refresh()
    } catch (caught) { setActionError(caught instanceof Error ? caught.message : '复制失败') }
    finally { setIsSubmitting(false) }
  }
  async function handleToggle(model: AdminModel, enabled: boolean) {
    if (!token) return
    try { await modelService.setEnabled(model.model_id, enabled, token); await refresh() }
    catch (caught) { setActionError(caught instanceof Error ? caught.message : '状态更新失败') }
  }
  async function handleProbe(model: AdminModel) {
    if (!token) return
    setProbingId(model.model_id); setActionError(null)
    try { const result = await modelService.probe(model.model_id, token); setProbeModel(result); await refresh() }
    catch (caught) { setActionError(caught instanceof Error ? caught.message : '探测失败') }
    finally { setProbingId(null) }
  }
  async function handleEditCapabilities(model: AdminModel) {
    setCapabilityModel(model)
    setCanUseText(model.confirmed_capabilities.operations.some((item) => item.name === 'chat' && item.input_modalities.includes('text')))
    setCanUseVision(model.confirmed_capabilities.operations.some((item) => item.name === 'chat' && item.input_modalities.includes('image')))
    setCanGenerateImage(model.confirmed_capabilities.operations.some((item) => item.name === 'image_generation'))
    setCanEditImage(model.confirmed_capabilities.operations.some((item) => item.name === 'image_editing'))
  }

  async function handleSaveCapabilities() {
    if (!token || !capabilityModel) return
    const operations: CapabilityOperation[] = []
    if (canUseText) {
      operations.push({
        name: 'chat',
        input_modalities: canUseVision ? ['text', 'image'] : ['text'],
        output_modalities: ['text'],
      })
    }
    if (canGenerateImage) {
      operations.push({
        name: 'image_generation',
        input_modalities: ['text'],
        output_modalities: ['image'],
      })
    }
    if (canEditImage) {
      operations.push({
        name: 'image_editing',
        input_modalities: ['text', 'image'],
        output_modalities: ['image'],
      })
    }
    setIsSubmitting(true); setActionError(null)
    try {
      await modelService.confirm(capabilityModel.model_id, operations, '管理员手动编辑能力', token)
      setCapabilityModel(null)
      await refresh()
    } catch (caught) {
      setActionError(caught instanceof Error ? caught.message : '能力保存失败')
    } finally {
      setIsSubmitting(false)
    }
  }

  async function handleDelete(model: AdminModel) {
    if (!token || !window.confirm(`确认归档 ${model.model_alias}？`)) return
    try { await modelService.remove(model.model_id, token); await refresh() }
    catch (caught) { setActionError(caught instanceof Error ? caught.message : '归档失败') }
  }

  return (
    <section className="mx-auto max-w-7xl space-y-5">
      <header className="flex flex-wrap items-end justify-between gap-4"><div><h1 className="text-2xl font-semibold">模型管理</h1><p className="mt-1 text-sm text-muted-foreground">登记连接、验证能力，并控制模型是否开放。</p></div><Button onClick={() => setEditing(null)}><Plus />添加模型</Button></header>
      {(error || actionError) && <p role="alert" className="rounded-md border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">{error || actionError}</p>}
      <ModelFilters filters={filters} onChange={setFilters} />
      <div className="overflow-x-auto rounded-lg border">
        <table className="w-full min-w-[760px] text-sm"><thead className="bg-muted/50 text-left text-xs text-muted-foreground"><tr><th className="px-4 py-3">模型</th><th className="px-4 py-3">供应商</th><th className="px-4 py-3">能力</th><th className="px-4 py-3">开放</th><th className="px-4 py-3 text-right">操作</th></tr></thead><tbody>
          {models.map((model) => <tr key={model.model_id} className="border-t hover:bg-muted/30"><td className="px-4 py-3"><p className="font-medium">{model.model_alias}</p><p className="text-xs text-muted-foreground">{model.model_name}</p></td><td className="px-4 py-3"><Badge>{model.provider}</Badge></td><td className="px-4 py-3">{hasTextChat(model) && <Badge tone="info"><Type className="mr-1 h-3 w-3" />文本</Badge>}{hasVisionChat(model) && <Badge tone="ai"><Eye className="mr-1 h-3 w-3" />视觉</Badge>}{hasImageGeneration(model) && <Badge tone="success"><Image className="mr-1 h-3 w-3" />生图</Badge>}{hasImageEditing(model) && <Badge tone="warning"><WandSparkles className="mr-1 h-3 w-3" />修图</Badge>}</td><td className="px-4 py-3"><Switch checked={model.enabled} aria-label={`启用 ${model.model_alias}`} onCheckedChange={(checked) => void handleToggle(model, checked)} /></td><td className="px-4 py-3"><div className="flex justify-end gap-1"><Button size="icon" variant="ghost" title="复制" aria-label={`复制 ${model.model_alias}`} onClick={() => setDuplicating(model)}><Copy /></Button><Button size="icon" variant="ghost" title="编辑" aria-label={`编辑 ${model.model_alias}`} onClick={() => setEditing(model)}><Pencil /></Button><Button size="icon" variant="ghost" title="重新探测" aria-label={`重新探测 ${model.model_alias}`} disabled={probingId === model.model_id} onClick={() => void handleProbe(model)}>{probingId === model.model_id ? <LoaderCircle className="animate-spin" /> : <RefreshCw />}</Button><Button size="sm" variant="outline" onClick={() => void handleEditCapabilities(model)}>编辑能力</Button><Button size="icon" variant="ghost" title="归档" onClick={() => void handleDelete(model)}><Trash2 /></Button></div></td></tr>)}
          {!models.length && !isLoading && <tr><td colSpan={5} className="px-4 py-12 text-center text-muted-foreground">尚未登记模型</td></tr>}
        </tbody></table>
      </div>
      <Dialog open={editing !== undefined} onOpenChange={(open) => { if (!open) setEditing(undefined) }}><DialogContent><DialogHeader><DialogTitle>{editing ? '编辑模型' : '添加模型'}</DialogTitle><DialogDescription>保存模型信息后，可从列表中手动探测文本、视觉、图片生成和图片编辑能力。</DialogDescription></DialogHeader>{actionError && <p role="alert" className="mb-3 text-sm text-destructive">{actionError}</p>}<ModelForm model={editing ?? undefined} isSubmitting={isSubmitting} onSubmit={handleSave} onEnabledChange={editing ? (enabled) => handleToggle(editing, enabled) : undefined} onCancel={() => setEditing(undefined)} />{editing && <div className="mt-5 border-t pt-5"><ProbeResultPanel result={editing.probe_result} /></div>}</DialogContent></Dialog>
      <Dialog open={duplicating !== null} onOpenChange={(open) => { if (!open) { setDuplicating(null); setActionError(null) } }}><DialogContent><DialogHeader><DialogTitle>复制模型</DialogTitle><DialogDescription>已填入原模型配置，只需修改模型名称。新副本默认禁用，需重新探测并确认能力。</DialogDescription></DialogHeader>{actionError && <p role="alert" className="mb-3 text-sm text-destructive">{actionError}</p>}{duplicating && <ModelForm key={duplicating.model_id} initialValues={{ provider: duplicating.provider as ModelFormValues['provider'], model_kind: duplicating.model_kind as ModelFormValues['model_kind'], base_url: duplicating.base_url, model_name: `${duplicating.model_name}-copy`, model_alias: `${duplicating.model_alias} 副本`, description: duplicating.description ?? '', tags: duplicating.tags, api_key: '' }} mode="duplicate" isSubmitting={isSubmitting} onSubmit={handleDuplicate} onCancel={() => setDuplicating(null)} />}</DialogContent></Dialog>
      <Dialog open={capabilityModel !== null} onOpenChange={(open) => { if (!open) setCapabilityModel(null) }}><DialogContent><DialogHeader><DialogTitle>编辑能力</DialogTitle><DialogDescription>手动设置后，下一次探测成功会用最新探测结果覆盖这些设置。</DialogDescription></DialogHeader><div className="space-y-3"><label className="flex items-center justify-between rounded-md border p-3 text-sm"><span><span className="block font-medium">文本对话</span><span className="text-xs text-muted-foreground">支持文本输入和文本输出</span></span><Switch checked={canUseText} onCheckedChange={setCanUseText} /></label><label className="flex items-center justify-between rounded-md border p-3 text-sm"><span><span className="block font-medium">视觉理解</span><span className="text-xs text-muted-foreground">支持图片输入和文本输出</span></span><Switch checked={canUseVision} disabled={!canUseText} onCheckedChange={setCanUseVision} /></label><label className="flex items-center justify-between rounded-md border p-3 text-sm"><span><span className="block font-medium">图片生成</span><span className="text-xs text-muted-foreground">支持文本输入和图片输出</span></span><Switch checked={canGenerateImage} onCheckedChange={setCanGenerateImage} /></label><label className="flex items-center justify-between rounded-md border p-3 text-sm"><span><span className="block font-medium">图片编辑</span><span className="text-xs text-muted-foreground">支持图片输入、文本指令和图片输出</span></span><Switch checked={canEditImage} onCheckedChange={setCanEditImage} /></label></div><div className="mt-5 flex justify-end gap-2"><Button variant="ghost" onClick={() => setCapabilityModel(null)}>取消</Button><Button disabled={isSubmitting} onClick={() => void handleSaveCapabilities()}>保存能力</Button></div></DialogContent></Dialog>
      <Dialog open={probeModel !== null} onOpenChange={(open) => { if (!open) setProbeModel(null) }}><DialogContent><DialogHeader><DialogTitle>探测结果</DialogTitle><DialogDescription>{probeModel?.model_alias} 的最新文本、视觉、图片生成和图片编辑能力探测结果</DialogDescription></DialogHeader><ProbeResultPanel result={probeModel?.probe_result ?? null} /></DialogContent></Dialog>
    </section>
  )
}
