import { CircleDot, CircleSlash, FileClock } from 'lucide-react'

import { Badge } from '@/components/ui/badge'

import type { AgentStatus } from '../types'

interface AgentStatusBadgeProps {
  status: AgentStatus
  draftLabel?: string
}

const labels: Record<AgentStatus, string> = {
  draft: '草稿',
  published: '已发布',
  archived: '已归档',
}

export function AgentStatusBadge({ status, draftLabel }: AgentStatusBadgeProps) {
  const Icon = status === 'published' ? CircleDot : status === 'archived' ? CircleSlash : FileClock
  const tone = status === 'published' ? 'live' : status === 'archived' ? 'idle' : 'warn'
  const label = status === 'draft' && draftLabel ? draftLabel : labels[status]
  return <Badge tone={tone}><Icon className="mr-1 h-3 w-3" />{label}</Badge>
}
