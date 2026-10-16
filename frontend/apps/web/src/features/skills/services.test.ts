import { describe, expect, it, vi } from 'vitest'

import { skillService } from './services'

function envelope<T>(data: T, code = 0, message = 'ok') {
  return new Response(JSON.stringify({ code, message, request_id: 'req', data, timestamp: '' }), { status: code === 0 ? 200 : 422 })
}

describe('skillService request contracts', () => {
  it('sends the JSON draft payload without frontend-only folders', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(envelope({ skill_id: 'skill.1' }))
    await skillService.createFromFiles({
      folders: ['references'],
      is_public: false,
      files: [{ path: 'SKILL.md', content: '---\nname: demo\ndescription: demo\n---', content_type: 'text/markdown' }],
    }, 'token')
    const request = fetchMock.mock.calls[0]?.[1] as RequestInit
    expect(JSON.parse(String(request.body))).toEqual({
      is_public: false,
      files: [{ path: 'SKILL.md', content: '---\nname: demo\ndescription: demo\n---', content_type: 'text/markdown' }],
    })
  })

  it('builds update and delete paths for nested files', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(envelope({ skill_id: 'skill.1' }))
      .mockResolvedValueOnce(envelope({ skill_id: 'skill.1' }))
    await skillService.upsertFile('skill.1', 'references/my guide.md', { path: 'references/my guide.md', content: 'x', content_type: 'text/markdown' }, 'token')
    await skillService.deleteFile('skill.1', 'references/my guide.md', 'token')
    expect(fetchMock.mock.calls[0]?.[0]).toContain('/skills/skill.1/files/references/my%20guide.md')
    expect(fetchMock.mock.calls[1]?.[0]).toContain('/skills/skill.1/files/references/my%20guide.md')
  })

  it('surfaces API errors for failed visibility changes', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(envelope(null, 42200, 'invalid visibility'))
    await expect(skillService.setVisibility('skill.1', true, 'token')).rejects.toMatchObject({ status: 422 })
  })
})
