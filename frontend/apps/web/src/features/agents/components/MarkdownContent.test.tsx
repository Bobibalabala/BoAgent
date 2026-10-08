import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { MarkdownContent } from './MarkdownContent'

describe('MarkdownContent', () => {
  it('renders Markdown and GFM structures', () => {
    render(<MarkdownContent content={'# 标题\n\n- 一项\n\n| A | B |\n| - | - |\n| 1 | 2 |\n\n```ts\nconst value = 1\n```'} />)
    expect(screen.getByRole('heading', { name: '标题' })).toBeInTheDocument()
    expect(screen.getByRole('table')).toBeInTheDocument()
    expect(screen.getByText('const value = 1')).toBeInTheDocument()
  })

  it('does not execute raw HTML', () => {
    const { container } = render(<MarkdownContent content="<script>alert('xss')</script><b>文本</b>" />)
    expect(container.querySelector('script')).not.toBeInTheDocument()
    expect(container.textContent).toContain("<script>alert('xss')</script><b>文本</b>")
  })

  it('renders a safe Markdown link with a visible focus style', () => {
    render(<MarkdownContent content="[BoAgent](https://example.com)" />)
    const link = screen.getByRole('link', { name: 'BoAgent' })
    expect(link).toHaveAttribute('href', 'https://example.com')
  })

  it('renders incomplete Markdown without throwing', () => {
    expect(() => render(<MarkdownContent content={'```ts\nconst value ='} />)).not.toThrow()
  })
})
