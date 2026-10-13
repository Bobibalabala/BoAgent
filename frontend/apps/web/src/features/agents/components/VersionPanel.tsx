import { History, LoaderCircle, Rocket, RotateCcw } from 'lucide-react'
import { useEffect, useState } from 'react'

import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'

import { agentService } from '../services'
import type { AgentVersion } from '../types'

interface VersionPanelProps {
  agentId: string
  token: string
  currentVersionId?: string | null
  onChanged: (agentId: string) => Promise<void>
  onError: (message: string) => void
  onSuccess: (message: string) => void
}

function formatTime(timestamp: number) {
  return new Intl.DateTimeFormat('zh-CN', { dateStyle: 'medium', timeStyle: 'short' }).format(timestamp)
}

export function VersionPanel({ agentId, token, currentVersionId, onChanged, onError, onSuccess }: VersionPanelProps) {
  const [versions, setVersions] = useState<AgentVersion[]>([])
  const [isOpen, setIsOpen] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [isPublishing, setIsPublishing] = useState(false)
  const [pendingRollback, setPendingRollback] = useState<AgentVersion | null>(null)
  const [isRollingBack, setIsRollingBack] = useState(false)

  async function loadVersions() {
    setIsLoading(true)
    try {
      const data = await agentService.listVersions(agentId, token)
      setVersions(data.slice(0, 5))
    } catch (error) {
      onError(error instanceof Error ? error.message : '版本列表加载失败')
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    void loadVersions()
  }, [agentId, token])

  async function publish() {
    if (isPublishing) return
    setIsPublishing(true)
    try {
      await agentService.publish(agentId, {}, token)
      onSuccess('Agent 已发布新版本')
      await onChanged(agentId)
      await loadVersions()
    } catch (error) {
      onError(error instanceof Error ? error.message : '发布失败，请稍后重试')
    } finally {
      setIsPublishing(false)
    }
  }

  async function confirmRollback() {
    if (!pendingRollback || isRollingBack) return
    setIsRollingBack(true)
    try {
      await agentService.rollback(agentId, pendingRollback.version_id, token)
      const rolledVersion = pendingRollback.version
      setPendingRollback(null)
      setIsOpen(false)
      onSuccess(`已回滚到 v${rolledVersion}`)
      await onChanged(agentId)
    } catch (error) {
      onError(error instanceof Error ? error.message : '回滚失败，请稍后重试')
    } finally {
      setIsRollingBack(false)
    }
  }

  return (
    <>
      <div className="flex items-center gap-2">
        <Button type="button" size="sm" variant="outline" className="min-w-[92px] justify-center" onClick={() => { setIsOpen(true); void loadVersions() }}>
          <History />
          查看版本
        </Button>
        <Button type="button" size="sm" className="min-w-[92px] justify-center" disabled={isPublishing} onClick={() => void publish()}>
          {isPublishing ? <LoaderCircle className="animate-spin" /> : <Rocket />}
          {isPublishing ? '发布中…' : '发布新版本'}
        </Button>
      </div>
      <Dialog open={isOpen} onOpenChange={setIsOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>发布版本</DialogTitle>
            <DialogDescription>显示最近 5 个发布版本。回滚只会恢复草稿，不会切换当前线上版本。</DialogDescription>
          </DialogHeader>
          <div className="space-y-2">
            {isLoading && <p className="py-6 text-center text-sm text-muted-foreground">正在加载版本…</p>}
            {!isLoading && !versions.length && (
              <p className="rounded-md border border-dashed p-6 text-center text-sm text-muted-foreground">暂无已发布版本。</p>
            )}
            {!isLoading && versions.map((item) => {
              const isCurrent = item.version_id === currentVersionId
              return (
                <div key={item.version_id} className="flex items-center justify-between rounded-md border px-3 py-2 text-sm">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="font-medium">v{item.version}</span>
                      {isCurrent && <span className="rounded-full bg-[var(--teal-soft)] px-2 py-0.5 text-[11px] font-medium text-[var(--teal)]">当前</span>}
                    </div>
                    <p className="mt-0.5 text-xs text-muted-foreground">{formatTime(item.published_at)}</p>
                  </div>
                  {!isCurrent && (
                    <Button type="button" variant="ghost" size="sm" onClick={() => setPendingRollback(item)}>
                      <RotateCcw />
                      回滚
                    </Button>
                  )}
                </div>
              )
            })}
          </div>
        </DialogContent>
      </Dialog>
      <Dialog open={pendingRollback !== null} onOpenChange={(open) => { if (!open && !isRollingBack) setPendingRollback(null) }}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>回滚到 v{pendingRollback?.version}</DialogTitle>
            <DialogDescription>该版本配置会恢复为草稿，当前线上版本保持不变。确认后可继续编辑并重新发布。</DialogDescription>
          </DialogHeader>
          <div className="flex justify-end gap-2">
            <Button variant="ghost" disabled={isRollingBack} onClick={() => setPendingRollback(null)}>取消</Button>
            <Button disabled={isRollingBack} onClick={() => void confirmRollback()}>
              {isRollingBack ? <LoaderCircle className="animate-spin" /> : <RotateCcw />}
              {isRollingBack ? '回滚中…' : '确认回滚'}
            </Button>
          </div>
        </DialogContent>
      </Dialog>
    </>
  )
}
