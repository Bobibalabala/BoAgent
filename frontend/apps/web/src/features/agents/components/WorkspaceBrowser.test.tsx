import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import type { WorkspaceFile } from '../workspace-service'
import { WorkspaceBrowser } from './WorkspaceBrowser'

const file: WorkspaceFile = {
  path: 'reports/summary.md',
  name: 'summary.md',
  size: 12,
  media_type: 'text/markdown',
  modified_at: 1000,
}

function renderBrowser(files: WorkspaceFile[]) {
  const onSelect = vi.fn()
  const onDownload = vi.fn()
  render(<WorkspaceBrowser files={files} isLoading={false} error={null} selectedPath={null} previewUrl={null} previewText={null} onRefresh={vi.fn()} onSelect={onSelect} onDownload={onDownload} onClosePreview={vi.fn()} />)
  return { onSelect, onDownload }
}

describe('WorkspaceBrowser', () => {
  it('shows the empty state when the Session workspace has no files', () => {
    renderBrowser([])
    expect(screen.getByText('当前会话还没有文件')).toBeInTheDocument()
  })

  it('shows file paths and invokes preview and download actions', () => {
    const { onSelect, onDownload } = renderBrowser([file])
    fireEvent.click(screen.getByRole('button', { name: /reports\/summary\.md/ }))
    fireEvent.click(screen.getByRole('button', { name: '下载 summary.md' }))
    expect(onSelect).toHaveBeenCalledWith(file)
    expect(onDownload).toHaveBeenCalledWith(file)
  })

  it('shows Markdown source by default and switches to rendered preview', () => {
    render(<WorkspaceBrowser files={[file]} isLoading={false} error={null} selectedPath={file.path} previewUrl={null} previewText={'# 标题\n\n**加粗文本**'} onRefresh={vi.fn()} onSelect={vi.fn()} onDownload={vi.fn()} onClosePreview={vi.fn()} />)

    const dialog = screen.getByRole('dialog')
    expect(dialog).toHaveClass('h-[80vh]', 'max-h-[80vh]', 'overflow-hidden')
    expect(screen.getByLabelText('Markdown 预览模式')).toHaveClass('inline-flex', 'items-center', 'gap-1')
    expect(screen.getByLabelText('Markdown 预览模式')).not.toHaveClass('border')
    expect(screen.getByRole('button', { name: '原文' })).toHaveAttribute('aria-pressed', 'true')
    expect(screen.getByText('# 标题 **加粗文本**')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Markdown 预览' }))
    expect(screen.getByRole('button', { name: 'Markdown 预览' })).toHaveAttribute('aria-pressed', 'true')
    expect(screen.getByRole('heading', { name: '标题' })).toBeInTheDocument()
    expect(screen.getByText('加粗文本').closest('strong')).toBeInTheDocument()
  })

  it('previews HTML in a sandboxed dialog without script permissions', () => {
    const htmlFile: WorkspaceFile = {
      ...file,
      name: 'index.html',
      path: 'site/index.html',
      size: 40,
      media_type: 'text/html',
    }
    render(<WorkspaceBrowser files={[htmlFile]} isLoading={false} error={null} selectedPath={htmlFile.path} previewUrl={null} previewText="<h1>Preview</h1><script>alert(1)</script>" onRefresh={vi.fn()} onSelect={vi.fn()} onDownload={vi.fn()} onClosePreview={vi.fn()} />)

    const preview = screen.getByTitle('HTML 预览：index.html')
    expect(preview.tagName).toBe('IFRAME')
    expect(preview).toHaveAttribute('sandbox', '')
    expect(preview).not.toHaveAttribute('allow', 'scripts')
    expect(preview).toHaveAttribute('srcdoc', expect.stringContaining('<script>alert(1)</script>'))
  })

  it('renders preview text as inert text', () => {
    render(<WorkspaceBrowser files={[file]} isLoading={false} error={null} selectedPath={file.path} previewUrl={null} previewText={'<script>alert(1)</script>'} onRefresh={vi.fn()} onSelect={vi.fn()} onDownload={vi.fn()} onClosePreview={vi.fn()} />)
    expect(screen.getByText('<script>alert(1)</script>')).toBeInTheDocument()
    expect(document.querySelector('script')).toBeNull()
  })
})
