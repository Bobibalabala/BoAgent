import { Eye, Image, Layers3, Search, Type, WandSparkles } from 'lucide-react'

import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'

import type { ModelSummary } from '../types'

interface ModelCatalogProps {
  models: ModelSummary[]
  isLoading: boolean
}

function hasText(model: ModelSummary) {
  return model.confirmed_capabilities.operations.some((operation) => operation.name === 'chat' && operation.input_modalities.includes('text'))
}

function hasVision(model: ModelSummary) {
  return model.confirmed_capabilities.operations.some((operation) => operation.input_modalities.includes('image'))
}

function hasImageGeneration(model: ModelSummary) {
  return model.confirmed_capabilities.operations.some((operation) => operation.name === 'image_generation')
}

function hasImageEditing(model: ModelSummary) {
  return model.confirmed_capabilities.operations.some((operation) => operation.name === 'image_editing')
}
function modelKindLabel(modelKind: string) {
  if (modelKind === 'chat') return '对话'
  if (modelKind === 'embedding') return '向量'
  if (modelKind === 'image') return '图像'
  return modelKind
}

export function ModelCatalog({ models, isLoading }: ModelCatalogProps) {
  if (isLoading) return <div className="py-16 text-center text-sm text-muted-foreground">正在加载模型目录…</div>
  if (!models.length) {
    return <div className="rounded-lg border border-dashed p-12 text-center"><Search className="mx-auto mb-3 h-7 w-7 text-muted-foreground" /><p className="font-medium">没有匹配的模型</p><p className="mt-1 text-sm text-muted-foreground">调整筛选条件后再试。</p></div>
  }
  return (
    <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
      {models.map((model) => (
        <Card key={model.model_id} className="transition-colors hover:border-primary/50">
          <CardHeader className="pb-3"><div className="flex items-start justify-between gap-3"><div><CardTitle className="text-base">{model.model_alias}</CardTitle><CardDescription className="mt-1">{model.provider} · {model.model_name}</CardDescription></div></div></CardHeader>
          <CardContent className="space-y-3"><p className="min-h-10 text-sm text-muted-foreground">{model.description || '暂无描述'}</p><div className="flex flex-wrap gap-1.5"><Badge tone="ai"><Layers3 className="mr-1 h-3 w-3" />{modelKindLabel(model.model_kind)}</Badge>{hasText(model) && <Badge tone="info"><Type className="mr-1 h-3 w-3" />文本</Badge>}{hasVision(model) && <Badge tone="ai"><Eye className="mr-1 h-3 w-3" />视觉</Badge>}{hasImageGeneration(model) && <Badge tone="success"><Image className="mr-1 h-3 w-3" />生图</Badge>}{hasImageEditing(model) && <Badge tone="warning"><WandSparkles className="mr-1 h-3 w-3" />修图</Badge>}</div></CardContent>
        </Card>
      ))}
    </div>
  )
}
