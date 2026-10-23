import * as React from "react"

import { cn } from "@/shared/utils/cn"

interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  tone?: "neutral" | "success" | "warning" | "danger" | "info" | "ai" | "live" | "idle" | "warn"
}

const tones = {
  neutral: "border-[var(--glass-border)] bg-[var(--surface)] text-[var(--fg-dim)]",
  success: "border-emerald-500/30 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400",
  warning: "border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-300",
  danger: "border-destructive/30 bg-destructive/10 text-destructive",
  info: "border-sky-500/30 bg-sky-500/10 text-sky-700 dark:text-sky-300",
  ai: "border-indigo-400/30 bg-indigo-400/10 text-indigo-600 dark:text-indigo-300",
  // C 方案状态徽章
  live: "border-transparent bg-[color-mix(in_srgb,var(--teal)_12%,transparent)] text-[var(--teal)]",
  idle: "border-transparent bg-white/5 text-[var(--fg-dim)]",
  warn: "border-transparent bg-[color-mix(in_srgb,var(--amber)_12%,transparent)] text-[var(--amber)]",
}

function Badge({ className, tone = "neutral", ...props }: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex h-6 items-center gap-1.5 rounded-full border px-2.5 text-xs font-semibold",
        tones[tone],
        className
      )}
      {...props}
    />
  )
}

export { Badge }
