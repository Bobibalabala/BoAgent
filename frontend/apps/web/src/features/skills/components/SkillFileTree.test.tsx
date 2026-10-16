import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'

import { SkillFileTree } from './SkillFileTree'

describe('SkillFileTree', () => {
  it('groups nested files and selects a file path', async () => {
    const user = userEvent.setup()
    const onSelect = vi.fn()
    render(<SkillFileTree files={[{ path: 'SKILL.md', object_key: 'skills/1/SKILL.md', size: 10, content_type: 'text/markdown' }, { path: 'references/guide.md', object_key: 'skills/1/references/guide.md', size: 20, content_type: 'text/markdown' }]} selectedPath="SKILL.md" onSelect={onSelect} />)
    const folder = screen.getByRole('button', { name: 'references' })
    expect(folder).toHaveAttribute('aria-expanded', 'false')
    await user.click(folder)
    expect(screen.getByText('references')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'guide.md' }))
    expect(onSelect).toHaveBeenCalledWith('references/guide.md')
  })
})
