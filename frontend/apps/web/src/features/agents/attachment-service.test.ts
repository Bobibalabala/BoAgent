import { afterEach, describe, expect, it, vi } from 'vitest'

import { attachmentService } from './attachment-service'

describe('attachmentService', () => {
  afterEach(() => vi.restoreAllMocks())

  it('uploads multipart data with the server session ID', async () => {
    const postForm = vi.spyOn((await import('@/shared/utils/api')).api, 'postForm').mockResolvedValue({
      file_id: 'file_1',
      session_id: 'session_1',
      filename: 'note.txt',
      mime_type: 'text/plain',
      size: 4,
    })
    const file = new File(['text'], 'note.txt', { type: 'text/plain' })

    await attachmentService.upload('agent/1', file, 'token', 'session_1')

    expect(postForm).toHaveBeenCalledWith(
      '/agents/agent%2F1/sessions/attachments',
      expect.any(FormData),
      'token',
    )
    const form = postForm.mock.calls[0][1] as FormData
    expect(form.get('file')).toBe(file)
    expect(form.get('session_id')).toBe('session_1')
  })

  it('uses an authenticated fetch for generated asset content', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(new Blob(['image']), { status: 200 }))
    Object.defineProperty(URL, 'createObjectURL', { configurable: true, value: vi.fn(() => 'blob:asset') })

    await expect(attachmentService.loadGeneratedImage('agent.1', 'session.1', 'asset.1', 'token')).resolves.toBe('blob:asset')

    expect(fetchMock).toHaveBeenCalledWith(
      `${(await import('@/shared/utils/api')).api.baseURL}/agents/agent.1/sessions/session.1/assets/asset.1/content`,
      { headers: { Authorization: 'Bearer token' } },
    )
  })
  it('retries generated asset content while the Turn asset is being persisted', async () => {
    vi.useFakeTimers()
    const responses = [
      new Response(null, { status: 404 }),
      new Response(null, { status: 404 }),
      new Response(new Blob(['image']), { status: 200 }),
    ]
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async () => responses.shift() as Response)
    Object.defineProperty(URL, 'createObjectURL', { configurable: true, value: vi.fn(() => 'blob:asset-retried') })

    const promise = attachmentService.loadGeneratedImage('agent.1', 'session.1', 'asset.1', 'token')
    await vi.runAllTimersAsync()

    await expect(promise).resolves.toBe('blob:asset-retried')
    expect(fetchMock).toHaveBeenCalledTimes(3)
    vi.useRealTimers()
  })


  it('downloads generated asset content with authentication and preserves the Blob', async () => {
    const blob = new Blob(['image'], { type: 'image/png' })
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(blob, { status: 200 }))

    await expect(attachmentService.downloadGeneratedImage('agent.1', 'session.1', 'asset.1', 'token', 'debug')).resolves.toEqual(blob)

    expect(fetchMock).toHaveBeenCalledWith(
      `${(await import('@/shared/utils/api')).api.baseURL}/agents/agent.1/sessions/session.1/assets/asset.1/content?mode=debug`,
      { headers: { Authorization: 'Bearer token' } },
    )
  })

  it('rejects failed generated asset downloads', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(null, { status: 403 }))

    await expect(attachmentService.downloadGeneratedImage('agent.1', 'session.1', 'asset.1', 'token')).rejects.toThrow('图片下载失败（403）')
  })

  it('uses an authenticated fetch for private image content', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(new Blob(['image']), { status: 200 }))
    Object.defineProperty(URL, 'createObjectURL', { configurable: true, value: vi.fn(() => 'blob:image') })
    const createUrl = vi.spyOn(URL, 'createObjectURL')

    await expect(attachmentService.loadImage('agent.1', 'session.1', 'file.1', 'token')).resolves.toBe('blob:image')

    expect(fetchMock).toHaveBeenCalledWith(
      `${(await import('@/shared/utils/api')).api.baseURL}/agents/agent.1/sessions/session.1/attachments/file.1/content`,
      { headers: { Authorization: 'Bearer token' } },
    )
    expect(createUrl).toHaveBeenCalledOnce()
  })
})
