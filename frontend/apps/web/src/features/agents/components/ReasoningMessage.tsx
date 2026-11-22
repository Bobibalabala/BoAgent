import { Brain, ChevronDown, ChevronRight } from 'lucide-react'
import { useState } from 'react'

import { MarkdownContent } from '@/features/agents/components/MarkdownContent'

interface ReasoningMessageProps {
  id: string
  content: string
  className?: string
}

function reasoningContentId(messageId: string) {
  return `reasoning-content-${messageId.replace(/[^a-zA-Z0-9_-]/g, '-')}`
}

export function ReasoningMessage({ id, content, className }: ReasoningMessageProps) {
  const [expanded, setExpanded] = useState(true)
  const contentId = reasoningContentId(id)

  if (!content) return null

  return <div className={`rounded-lg border border-dashed bg-muted/40 px-3 py-2 text-sm ${className ?? ''}`}>
    <button type="button" className="flex min-h-8 w-full items-center gap-2 text-left text-xs font-medium text-muted-foreground" aria-expanded={expanded} aria-controls={contentId} aria-label={`${expanded ? '收起' : '展开'}思考过程`} onClick={() => setExpanded((value) => !value)}>
      {expanded ? <ChevronDown className="h-4 w-4" aria-hidden="true" /> : <ChevronRight className="h-4 w-4" aria-hidden="true" />}
      <Brain className="h-4 w-4" aria-hidden="true" />
      <span>思考过程</span>
      <span className="ml-auto">{expanded ? '收起' : '展开'}</span>
    </button>
    {expanded && <div id={contentId} className="mt-2 text-xs text-muted-foreground"><MarkdownContent content={content} /></div>}
  </div>
}
