import { Download, LoaderCircle } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import type { MouseEvent } from 'react'

interface GeneratedImageProps {
  src: string
  filename: string
  onDownload: () => Promise<Blob>
}

export function GeneratedImage({ src, filename, onDownload }: GeneratedImageProps) {
  const [isOpen, setIsOpen] = useState(false)
  const [isDownloading, setIsDownloading] = useState(false)
  const [downloadError, setDownloadError] = useState(false)
  const containerRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!isOpen) return
    const handlePointerDown = (event: PointerEvent) => {
      if (!containerRef.current?.contains(event.target as Node)) setIsOpen(false)
    }
    document.addEventListener('pointerdown', handlePointerDown)
    return () => document.removeEventListener('pointerdown', handlePointerDown)
  }, [isOpen])

  async function handleDownload(event: MouseEvent<HTMLButtonElement>) {
    event.stopPropagation()
    if (isDownloading) return
    setIsDownloading(true)
    setDownloadError(false)
    try {
      const blob = await onDownload()
      const url = URL.createObjectURL(blob)
      const anchor = document.createElement('a')
      anchor.href = url
      anchor.download = filename
      anchor.click()
      window.setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch {
      setDownloadError(true)
    } finally {
      setIsDownloading(false)
    }
  }

  return <div
    ref={containerRef}
    className="group relative inline-block w-fit max-w-full outline-none"
    tabIndex={0}
    role="group"
    aria-label={`生成图片：${filename}`}
    onClick={() => setIsOpen((value) => !value)}
  >
    <img src={src} alt={filename} className="block max-h-80 max-w-full rounded-lg border object-contain" />
    <div className={`absolute inset-x-0 bottom-0 flex h-10 items-center justify-center bg-black/55 text-white transition-opacity ${isOpen ? 'opacity-100' : 'opacity-0 group-hover:opacity-100 group-focus-within:opacity-100'}`}>
      <button
        type="button"
        className="inline-flex h-full w-full items-center justify-center gap-2 border-0 bg-transparent px-4 text-xs font-medium text-white outline-none transition-colors hover:bg-white/10 focus-visible:bg-white/10 focus-visible:ring-2 focus-visible:ring-white/80 disabled:pointer-events-none disabled:opacity-60"
        aria-label={`下载图片 ${filename}`}
        disabled={isDownloading}
        onClick={handleDownload}
      >
        {isDownloading ? <LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" /> : <Download className="h-4 w-4" aria-hidden="true" />}
        {isDownloading ? '下载中…' : downloadError ? '下载失败，重试' : '下载'}
      </button>
    </div>
  </div>
}
