import { History, LoaderCircle, Rocket, RotateCcw } from 'lucide-react'
import { useEffect, useState } from 'react'

import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Textarea } from '@/components/ui/textarea'

import { agentService } from '../services'
import type { AgentStatus, AgentVersion } from '../types'

interface VersionPanelProps {
  agentId: string
  token: string
  status: AgentStatus
  draftName: string
  currentVersionId?: string | null
  onChanged: (agentId: string) => Promise<void>
  onError: (message: string) => void
  onSuccess: (message: string) => void
}

function formatTime(timestamp: number) {
  return new Intl.DateTimeFormat('zh-CN', { dateStyle: 'medium', timeStyle: 'short' }).format(timestamp)
}

function snapshotName(version: AgentVersion | undefined) {
  const name = version?.snapshot.name
  return typeof name === 'string' && name.trim() ? name : '未命名 Agent'
}

export function VersionPanel({ agentId, token, status, draftName, currentVersionId, onChanged, onError, onSuccess }: VersionPanelProps) {
  const [versions, setVersions] = useState<AgentVersion[]>([])
  const [isOpen, setIsOpen] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [isPublishing, setIsPublishing] = useState(false)
  const [isPublishDialogOpen, setIsPublishDialogOpen] = useState(false)
  const [releaseNote, setReleaseNote] = useState('')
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

  const nextVersion = Math.max(0, ...versions.map((item) => item.version)) + 1
  const publishedVersion = versions.find((item) => item.version_id === currentVersionId)

  async function publish() {
    if (isPublishing || status !== 'draft') return
    setIsPublishing(true)
    try {
      const normalizedNote = releaseNote.trim()
      await agentService.publish(agentId, { release_note: normalizedNote || null }, token)
      await onChanged(agentId)
      setIsPublishDialogOpen(false)
      setReleaseNote('')
      onSuccess('Agent 已发布新版本')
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
        <Button type="button" size="sm" className="min-w-[92px] justify-center" disabled={isPublishing || status !== 'draft'} title={status === 'draft' ? undefined : '只有草稿状态的 Agent 可以发布'} onClick={() => setIsPublishDialogOpen(true)}>
          {isPublishing ? <LoaderCircle className="animate-spin" /> : <Rocket />}
          {isPublishing ? '发布中…' : '发布新版本'}
        </Button>
      </div>
      <Dialog open={isPublishDialogOpen} onOpenChange={(open) => { if (!isPublishing) setIsPublishDialogOpen(open) }}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>发布 v{nextVersion}</DialogTitle>
            <DialogDescription>确认发布当前草稿为 v{nextVersion}。发布备注可选，最多 500 个字符。</DialogDescription>
          </DialogHeader>
          <div className="grid gap-2 rounded-md border bg-muted/30 p-3 text-sm">
            <div className="flex items-start justify-between gap-3"><span className="text-muted-foreground">草稿版本</span><span className="max-w-[70%] break-words text-right font-medium">{draftName || '未命名 Agent'}</span></div>
            <div className="flex items-start justify-between gap-3"><span className="text-muted-foreground">发布版本</span><span className="max-w-[70%] break-words text-right font-medium">{currentVersionId ? `v${publishedVersion?.version ?? '未知'} · ${snapshotName(publishedVersion)}` : '尚未发布'}</span></div>
          </div>
          <label className="block text-sm font-medium" htmlFor="release-note">
            发布备注
            <Textarea id="release-note" aria-label="发布备注" className="mt-2" maxLength={500} value={releaseNote} onChange={(event) => setReleaseNote(event.target.value)} placeholder="例如：更新 MCP 工具绑定和系统提示词" />
            <span className="mt-1 block text-right text-xs font-normal text-muted-foreground">{releaseNote.length} / 500</span>
          </label>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="ghost" disabled={isPublishing} onClick={() => setIsPublishDialogOpen(false)}>取消</Button>
            <Button type="button" disabled={isPublishing} onClick={() => void publish()}>
              {isPublishing ? <LoaderCircle className="animate-spin" /> : <Rocket />}
              {isPublishing ? '发布中…' : '确认发布'}
            </Button>
          </div>
        </DialogContent>
      </Dialog>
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
                      <span className="max-w-[220px] truncate text-xs text-muted-foreground">{snapshotName(item)}</span>
                      {isCurrent && <span className="rounded-full bg-[var(--teal-soft)] px-2 py-0.5 text-[11px] font-medium text-[var(--teal)]">当前</span>}
                    </div>
                    <p className="mt-0.5 text-xs text-muted-foreground">{formatTime(item.published_at)}</p>
                    <p className="mt-1 break-words text-xs text-muted-foreground">备注：{item.release_note || '无'}</p>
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
