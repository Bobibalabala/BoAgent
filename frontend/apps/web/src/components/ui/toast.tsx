import { CheckCircle2, X, XCircle } from 'lucide-react'
import { useEffect } from 'react'

import { Button } from '@/components/ui/button'

export type ToastTone = 'success' | 'error'

interface ToastProps {
  message: string
  tone: ToastTone
  onClose: () => void
}

export function Toast({ message, tone, onClose }: ToastProps) {
  useEffect(() => {
    const timer = window.setTimeout(onClose, 3600)
    return () => window.clearTimeout(timer)
  }, [message, onClose])

  const isSuccess = tone === 'success'
  const Icon = isSuccess ? CheckCircle2 : XCircle

  return (
    <div
      role={isSuccess ? 'status' : 'alert'}
      className={`fixed right-4 top-4 z-50 flex max-w-[calc(100vw-2rem)] items-start gap-3 rounded-lg border px-4 py-3 text-sm shadow-lg backdrop-blur transition-opacity duration-300 ${
        isSuccess
          ? 'border-emerald-500/30 bg-emerald-950/90 text-emerald-100'
          : 'border-destructive/30 bg-destructive/90 text-destructive-foreground'
      }`}
    >
      <Icon className="mt-0.5 h-4 w-4 shrink-0" />
      <span className="pr-2">{message}</span>
      <Button
        type="button"
        variant="ghost"
        size="icon"
        className="-mr-2 -mt-1 h-7 w-7 text-current hover:bg-white/10 hover:text-current"
        aria-label="关闭通知"
        onClick={onClose}
      >
        <X />
      </Button>
    </div>
  )
}
