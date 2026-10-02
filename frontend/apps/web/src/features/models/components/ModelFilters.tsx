import { X } from 'lucide-react'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'

import type { ModelFilters as ModelFiltersType } from '../types'

interface ModelFiltersProps {
  filters: ModelFiltersType
  onChange: (filters: ModelFiltersType) => void
}

export function ModelFilters({ filters, onChange }: ModelFiltersProps) {
  const hasKeyword = Boolean(filters.keyword)

  return (
    <div className="flex items-center gap-2 border-b pb-4">
      <Input
        aria-label="模型搜索"
        className="h-9 min-w-64 flex-1"
        placeholder="搜索模型名称、别名或描述"
        value={filters.keyword ?? ''}
        onChange={(event) => onChange({ ...filters, keyword: event.target.value || undefined })}
      />
      {hasKeyword && (
        <Button
          aria-label="清除搜索"
          className="h-9"
          variant="ghost"
          onClick={() => onChange({ ...filters, keyword: undefined })}
        >
          <X className="h-4 w-4" />
          清除
        </Button>
      )}
    </div>
  )
}
