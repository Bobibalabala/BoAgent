import { useEffect } from 'react'

import { ModelCatalog } from '@/features/models/components/ModelCatalog'
import { ModelFilters } from '@/features/models/components/ModelFilters'
import { useModelStore } from '@/features/models/stores'
import { useAuthStore } from '@/shared/stores/auth'

export function ModelsPage() {
  const token = useAuthStore((state) => state.accessToken)
  const models = useModelStore((state) => state.models)
  const filters = useModelStore((state) => state.filters)
  const isLoading = useModelStore((state) => state.isLoading)
  const error = useModelStore((state) => state.error)
  const setFilters = useModelStore((state) => state.setFilters)
  const fetchModels = useModelStore((state) => state.fetchModels)

  useEffect(() => {
    if (token) void fetchModels(token)
  }, [fetchModels, filters.keyword, token])

  return (
    <section className="mx-auto max-w-7xl space-y-5">
      <header>
        <h1 className="text-2xl font-semibold">模型目录</h1>
        <p className="mt-1 text-sm text-muted-foreground">浏览管理员已开放的模型。</p>
      </header>
      <ModelFilters filters={filters} onChange={setFilters} />
      {error && (
        <p
          role="alert"
          className="rounded-md border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive"
        >
          {error}
        </p>
      )}
      <ModelCatalog models={models} isLoading={isLoading} />
    </section>
  )
}
