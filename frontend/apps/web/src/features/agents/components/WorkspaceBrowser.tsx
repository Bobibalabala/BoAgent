import { Download, File, FileImage, FileText, LoaderCircle, RefreshCw } from 'lucide-react'
import { useMemo, useState } from 'react'

import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { MarkdownContent } from '@/features/agents/components/MarkdownContent'

import type { WorkspaceFile } from '../workspace-service'

interface WorkspaceBrowserProps {
  files: WorkspaceFile[]
  isLoading: boolean
  error: string | null
  selectedPath: string | null
  previewUrl: string | null
  previewText: string | null
  onRefresh: () => void
  onSelect: (file: WorkspaceFile) => void
  onDownload: (file: WorkspaceFile) => void
  onClosePreview: () => void
}

function formatSize(size: number) {
  if (size < 1024) return `${size} B`
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`
  return `${(size / (1024 * 1024)).toFixed(1)} MB`
}

function iconFor(file: WorkspaceFile) {
  if (file.media_type.startsWith('image/')) return <FileImage className="h-4 w-4 shrink-0" aria-hidden="true" />
  if (file.media_type.startsWith('text/')) return <FileText className="h-4 w-4 shrink-0" aria-hidden="true" />
  return <File className="h-4 w-4 shrink-0" aria-hidden="true" />
}

export function WorkspaceBrowser({ files, isLoading, error, selectedPath, previewUrl, previewText, onRefresh, onSelect, onDownload, onClosePreview }: WorkspaceBrowserProps) {
  const [markdownMode, setMarkdownMode] = useState<'source' | 'rendered'>('source')
  const selectedFile = useMemo(() => files.find((file) => file.path === selectedPath) ?? null, [files, selectedPath])
  const isMarkdown = selectedFile?.media_type === 'text/markdown' || selectedFile?.name.toLowerCase().endsWith('.md') || selectedFile?.name.toLowerCase().endsWith('.markdown')
  const isImage = selectedFile?.media_type.startsWith('image/') && ['image/png', 'image/jpeg', 'image/webp'].includes(selectedFile.media_type)
  const isHtml = selectedFile?.media_type === 'text/html'
  const canPreview = selectedFile !== null && selectedFile.size <= (isHtml ? 5 * 1024 * 1024 : 1024 * 1024) && (isHtml || ['text/plain', 'text/markdown', 'text/csv', 'image/png', 'image/jpeg', 'image/webp'].includes(selectedFile.media_type))
  return (
    <section aria-label="工作区文件" className="flex min-h-0 min-w-0 flex-col border-t bg-background sm:border-l sm:border-t-0">
      <header className="flex shrink-0 items-center justify-between gap-2 border-b px-3 py-2.5">
        <div className="min-w-0">
          <h3 className="text-sm font-semibold">工作区</h3>
          <p className="text-[11px] text-muted-foreground">{files.length} 个文件</p>
        </div>
        <Button type="button" size="icon" variant="ghost" className="h-8 w-8" aria-label="刷新工作区文件" title="刷新工作区文件" onClick={onRefresh} disabled={isLoading}>
          {isLoading ? <LoaderCircle className="animate-spin" /> : <RefreshCw />}
        </Button>
      </header>
      {error && <p role="alert" className="border-b px-3 py-2 text-xs text-destructive">{error}</p>}
      <div className="min-h-24 flex-1 overflow-y-auto">
        {!isLoading && !error && files.length === 0 && <p className="px-3 py-6 text-center text-xs text-muted-foreground">当前会话还没有文件</p>}
        {files.map((file) => (
          <div key={file.path} className={`flex min-w-0 items-center gap-2 border-b px-3 py-2 text-xs ${selectedPath === file.path ? 'bg-muted' : 'hover:bg-muted/50'}`}>
            <button type="button" aria-label={`预览 ${file.path}`} className="flex min-w-0 flex-1 items-center gap-2 text-left" onClick={() => { setMarkdownMode('source'); onSelect(file) }} title={`预览 ${file.path}`}>
              {iconFor(file)}
              <span className="min-w-0 flex-1 truncate">{file.path}</span>
              <span className="shrink-0 text-[10px] text-muted-foreground">{formatSize(file.size)}</span>
            </button>
            <Button type="button" size="icon" variant="ghost" className="h-7 w-7 shrink-0" aria-label={`下载 ${file.name}`} title={`下载 ${file.name}`} onClick={() => onDownload(file)}><Download /></Button>
          </div>
        ))}
      </div>
      <Dialog open={Boolean(selectedFile)} onOpenChange={(open) => { if (!open) onClosePreview() }}>
        <DialogContent className="flex h-[80vh] max-h-[80vh] max-w-4xl flex-col gap-0 overflow-hidden p-0">
          <DialogHeader className="shrink-0 border-b px-5 py-4 pr-14">
            <DialogTitle className="truncate text-sm">{selectedFile?.path}</DialogTitle>
            <DialogDescription>{selectedFile ? `${formatSize(selectedFile.size)} · ${selectedFile.media_type}` : ''}</DialogDescription>
          </DialogHeader>
          <div className="min-h-0 flex-1 overflow-y-auto p-5">
            {isMarkdown && <div className="mb-4 inline-flex items-center gap-1" aria-label="Markdown 预览模式"><Button type="button" size="sm" variant={markdownMode === 'source' ? 'secondary' : 'ghost'} aria-pressed={markdownMode === 'source'} onClick={() => setMarkdownMode('source')}>原文</Button><Button type="button" size="sm" variant={markdownMode === 'rendered' ? 'secondary' : 'ghost'} aria-pressed={markdownMode === 'rendered'} onClick={() => setMarkdownMode('rendered')}>Markdown 预览</Button></div>}
            {selectedFile && isMarkdown && markdownMode === 'rendered' && previewText !== null ? <MarkdownContent content={previewText} className="text-sm" /> : selectedFile && isImage && previewUrl ? <img alt={selectedFile.name} className="mx-auto max-h-[65vh] max-w-full object-contain" src={previewUrl} /> : selectedFile && isHtml && previewText !== null ? <iframe title={`HTML 预览：${selectedFile.name}`} className="h-[65vh] w-full border bg-white" sandbox="" referrerPolicy="no-referrer" srcDoc={previewText} /> : previewText !== null ? <pre className="whitespace-pre-wrap break-words text-xs">{previewText}</pre> : canPreview ? <p role="status" className="text-sm text-muted-foreground">正在加载预览…</p> : <p className="text-sm text-muted-foreground">此文件不支持预览或文件过大，请下载查看。</p>}
          </div>
        </DialogContent>
      </Dialog>
    </section>
  )
}
