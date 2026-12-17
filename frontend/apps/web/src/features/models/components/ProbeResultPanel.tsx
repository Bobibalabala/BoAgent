import { CheckCircle2, CircleAlert, Eye, Image, MessageSquareText, WandSparkles } from 'lucide-react'

import { Badge } from '@/components/ui/badge'

import type { ProbeItem, ProbeResult } from '../types'

interface ProbeResultPanelProps {
  result: ProbeResult | null
}

function ProbeRow({ icon, label, item }: { icon: React.ReactNode; label: string; item: ProbeItem }) {
  const tone = item.status === 'supported' ? 'success' : item.status === 'unsupported' ? 'warning' : item.status === 'skipped' ? 'neutral' : 'danger'
  const labelText = item.status === 'supported' ? '支持' : item.status === 'unsupported' ? '不支持' : item.status === 'skipped' ? '未探测' : '探测异常'

  return (
    <div className="flex items-start justify-between gap-4 rounded-md border p-3">
      <div className="flex min-w-0 gap-3">
        <div className="mt-0.5 text-muted-foreground">{icon}</div>
        <div className="min-w-0">
          <p className="text-sm font-medium">{label}</p>
          {item.error && <p className="mt-1 break-words text-xs text-muted-foreground">{item.error}</p>}
        </div>
      </div>
      <Badge tone={tone}>{labelText}</Badge>
    </div>
  )
}

export function ProbeResultPanel({ result }: ProbeResultPanelProps) {
  if (!result) {
    return (
      <div className="flex items-center gap-2 rounded-md border border-dashed p-4 text-sm text-muted-foreground">
        <CircleAlert className="h-4 w-4" />
        尚无探测结果
      </div>
    )
  }

  return (
    <div className="space-y-2">
      <ProbeRow icon={<MessageSquareText className="h-4 w-4" />} label="文本响应" item={result.text} />
      <ProbeRow icon={<Eye className="h-4 w-4" />} label="图片理解" item={result.vision} />
      {result.image_generation && <ProbeRow icon={<Image className="h-4 w-4" />} label="图片生成" item={result.image_generation} />}
      {result.image_editing && <ProbeRow icon={<WandSparkles className="h-4 w-4" />} label="图片编辑" item={result.image_editing} />}
      {result.text.supported && (
        <p className="flex items-center gap-1.5 text-xs text-muted-foreground">
          <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" />
          自动探测仅作为依据，能力需管理员确认后才会生效。
        </p>
      )}
    </div>
  )
}
