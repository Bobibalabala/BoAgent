import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { GeneratedImage } from './GeneratedImage'

describe('GeneratedImage', () => {
  afterEach(() => vi.restoreAllMocks())

  it('shows an accessible download control on focus', () => {
    render(<GeneratedImage src="blob:image" filename="generated.png" onDownload={vi.fn()} />)

    const container = screen.getByRole('group', { name: '生成图片：generated.png' })
    fireEvent.focus(container)

    expect(screen.getByRole('button', { name: '下载图片 generated.png' })).toBeInTheDocument()
    expect(screen.getByText('下载')).toBeInTheDocument()
  })

  it('reveals the action area when the image is clicked', async () => {
    const user = userEvent.setup()
    render(<GeneratedImage src="blob:image" filename="generated.png" onDownload={vi.fn()} />)

    await user.click(screen.getByRole('group', { name: '生成图片：generated.png' }))

    expect(screen.getByText('下载')).toBeInTheDocument()
  })

  it('downloads when clicking the empty area of the overlay', async () => {
    const user = userEvent.setup()
    const blob = new Blob(['image'], { type: 'image/png' })
    const onDownload = vi.fn().mockResolvedValue(blob)
    render(<GeneratedImage src="blob:image" filename="generated.png" onDownload={onDownload} />)

    await user.click(screen.getByRole('group', { name: '生成图片：generated.png' }))
    const downloadButton = screen.getByRole('button', { name: '下载图片 generated.png' })
    await user.click(downloadButton)

    await waitFor(() => expect(onDownload).toHaveBeenCalledOnce())
  })

  it('downloads the Blob with the supplied filename', async () => {
    const user = userEvent.setup()
    const blob = new Blob(['image'], { type: 'image/png' })
    const onDownload = vi.fn().mockResolvedValue(blob)
    const originalCreateElement = document.createElement.bind(document)
    let anchor: HTMLAnchorElement | undefined
    vi.spyOn(document, 'createElement').mockImplementation(((tagName: string) => {
      const element = originalCreateElement(tagName)
      if (tagName === 'a') anchor = element as HTMLAnchorElement
      return element
    }) as typeof document.createElement)
    Object.defineProperty(URL, 'createObjectURL', { configurable: true, value: vi.fn(() => 'blob:download') })
    const anchorClick = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => undefined)
    render(<GeneratedImage src="blob:image" filename="generated.png" onDownload={onDownload} />)

    await user.click(screen.getByRole('group', { name: '生成图片：generated.png' }))
    await user.click(screen.getByRole('button', { name: '下载图片 generated.png' }))

    await waitFor(() => expect(onDownload).toHaveBeenCalledOnce())
    expect(anchor).toBeDefined()
    expect(anchor?.href).toContain('blob:download')
    expect(anchor?.download).toBe('generated.png')
    expect(anchorClick).toHaveBeenCalledOnce()
  })

  it('shows a retry label when downloading fails', async () => {
    const user = userEvent.setup()
    const onDownload = vi.fn().mockRejectedValue(new Error('download failed'))
    render(<GeneratedImage src="blob:image" filename="generated.png" onDownload={onDownload} />)

    await user.click(screen.getByRole('group', { name: '生成图片：generated.png' }))
    await user.click(screen.getByRole('button', { name: '下载图片 generated.png' }))

    expect(await screen.findByText('下载失败，重试')).toBeInTheDocument()
  })
})
