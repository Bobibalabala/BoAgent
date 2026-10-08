import { Check, Code2, Copy, ExternalLink, MessageCircle } from 'lucide-react'
import { useState } from 'react'

import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import type { Agent } from '@/features/agents/types'

interface InvokeDialogProps {
  agent: Agent | null
  open: boolean
  onOpenChange: (open: boolean) => void
}

type InvokeMode = 'options' | 'api'

function curlExample(agentId: string) {
  return `curl -N -X POST \\
  '/api/v1/agents/${encodeURIComponent(agentId)}/turn/stream' \\
  -H 'Accept: text/event-stream' \\
  -H 'Content-Type: application/json' \\
  -H 'Authorization: Bearer <ACCESS_TOKEN>' \\
  -d '{
    "message": "你好，请介绍一下你自己",
    "session_id": "session_123",
    "version": "published"
  }'`
}

export function InvokeDialog({ agent, open, onOpenChange }: InvokeDialogProps) {
  const [mode, setMode] = useState<InvokeMode>('options')
  const [copied, setCopied] = useState(false)
  const isAvailable = Boolean(agent?.enabled && agent.published_version)

  function handleOpenChange(value: boolean) {
    if (!value) {
      setMode('options')
      setCopied(false)
    }
    onOpenChange(value)
  }

  function openChat() {
    if (!agent || !isAvailable) return
    window.open(`/chat/${encodeURIComponent(agent.agent_id)}`, '_blank', 'noopener,noreferrer')
    onOpenChange(false)
  }

  async function copyCurl() {
    if (!agent) return
    await navigator.clipboard.writeText(curlExample(agent.agent_id))
    setCopied(true)
    window.setTimeout(() => setCopied(false), 1600)
  }

  return <Dialog open={open} onOpenChange={handleOpenChange}><DialogContent className="max-w-xl"><DialogHeader><DialogTitle>调用「{agent?.name}」</DialogTitle><DialogDescription>选择一种方式使用已发布版本。当前调用仅限登录用户。</DialogDescription></DialogHeader>{mode === 'options' ? <div className="grid gap-3"><button type="button" className="flex min-h-24 items-center gap-4 rounded-lg border p-4 text-left transition-colors hover:border-primary hover:bg-accent disabled:cursor-not-allowed disabled:opacity-50" disabled={!isAvailable} onClick={openChat}><span className="rounded-lg bg-primary/10 p-3 text-primary"><MessageCircle className="h-5 w-5" /></span><span className="min-w-0 flex-1"><span className="flex items-center gap-2 font-medium">H5 对话<ExternalLink className="h-4 w-4 text-muted-foreground" /></span><span className="mt-1 block text-sm text-muted-foreground">在新浏览器页签中体验已发布的 Agent</span></span></button><button type="button" className="flex min-h-24 items-center gap-4 rounded-lg border p-4 text-left transition-colors hover:border-primary hover:bg-accent disabled:cursor-not-allowed disabled:opacity-50" disabled={!isAvailable} onClick={() => setMode('api')}><span className="rounded-lg bg-primary/10 p-3 text-primary"><Code2 className="h-5 w-5" /></span><span className="min-w-0 flex-1"><span className="font-medium">API 调用</span><span className="mt-1 block text-sm text-muted-foreground">查看 cURL 请求和 SSE 事件说明</span></span></button>{!isAvailable && <p role="alert" className="rounded-md border border-amber-300/50 bg-amber-50/60 px-3 py-2 text-sm text-amber-800 dark:bg-amber-950/20 dark:text-amber-200">Agent 需要已启用并完成发布后才能正式调用。</p>}</div> : <div className="space-y-4"><div className="flex items-center justify-between"><Button type="button" variant="ghost" size="sm" onClick={() => setMode('options')}>返回调用方式</Button><Button type="button" variant="outline" size="sm" onClick={() => void copyCurl()}>{copied ? <Check /> : <Copy />}{copied ? '已复制' : '复制 cURL'}</Button></div><div><p className="mb-2 text-sm font-medium">请求地址</p><code className="block overflow-x-auto rounded-md bg-muted p-3 text-xs">POST /api/v1/agents/{agent?.agent_id}/turn/stream</code></div><div><p className="mb-2 text-sm font-medium">请求体</p><pre className="overflow-x-auto rounded-md bg-muted p-3 text-xs">{`{
  "message": "你好",
  "session_id": "可选",
  "version": "published"
}`}</pre></div><div><p className="mb-2 text-sm font-medium">cURL</p><pre className="max-h-52 overflow-auto whitespace-pre-wrap break-words rounded-md bg-muted p-3 text-xs">{agent ? curlExample(agent.agent_id) : ''}</pre></div><p className="text-xs text-muted-foreground">使用当前登录用户的 Bearer Token。示例中的 &lt;ACCESS_TOKEN&gt; 仅为占位符，请勿将真实 Token 分享给他人。响应为 SSE 流，事件名为 <code>turn.chunk</code>。</p></div>}</DialogContent></Dialog>
}
