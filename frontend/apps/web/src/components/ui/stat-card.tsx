import type { CSSProperties, HTMLAttributes, ReactNode } from 'react'

import { cn } from '@/shared/utils/cn'
import { GlassCard } from '@/components/ui/glass-card'
import { CountUp } from '@/components/ui/count-up'

export interface StatCardProps extends HTMLAttributes<HTMLDivElement> {
  label: string
  /** 数值：给数字则 count-up 动画，给节点则直接渲染 */
  value?: number | ReactNode
  /** 数值后缀（如单位 s） */
  suffix?: string
  /** delta 方向与文本 */
  delta?: { direction: 'up' | 'down'; text: string }
  /** bento 跨列 */
  wide?: boolean
  /** bento 跨行 */
  tall?: boolean
  /** 是否启用入场动画 */
  rise?: boolean
}

/**
 * C 方案 bento 统计卡
 * label + 大数值（Space Grotesk，可 count-up）+ delta
 */
export function StatCard({
  label,
  value,
  suffix,
  delta,
  wide,
  tall,
  className,
  children,
  rise = true,
  ...props
}: StatCardProps) {
  return (
    <GlassCard
      className={cn('stat-card', wide && 'wide', tall && 'tall', className)}
      hover="stat"
      rise={rise}
      {...props}
    >
      <div className="stat-label">{label}</div>
      <div className={cn('stat-value', tall && 'stat-value--tall')}>
        {typeof value === 'number' ? <CountUp target={value} /> : value}
        {suffix && <span className="stat-value__suffix">{suffix}</span>}
      </div>
      {delta && (
        <div
          className={cn(
            'stat-delta',
            delta.direction === 'up' ? 'stat-delta--up' : 'stat-delta--down'
          )}
        >
          {delta.direction === 'up' ? '↑' : '↓'} {delta.text}
        </div>
      )}
      {children}
    </GlassCard>
  )
}

/* ---------- conic 进度环 ---------- */
export function ProgressRing({ percent, label }: { percent: number; label?: string }) {
  const deg = Math.round((percent / 100) * 360)
  return (
    <div className="progress-ring" style={{ '--ring-deg': `${deg}deg` } as CSSProperties}>
      <span>{label ?? `${percent}%`}</span>
    </div>
  )
}

/* ---------- sparkline 柱组 ---------- */
export function Sparkline({ data }: { data: number[] }) {
  return (
    <div className="spark" aria-hidden="true">
      {data.map((h, i) => (
        <i key={i} style={{ height: `${h}%` }} />
      ))}
    </div>
  )
}

/* ---------- 模型分布行 ---------- */
export interface ModelDistRow {
  name: string
  percent: number
  gradient: string
}

export function ModelDistribution({ rows }: { rows: ModelDistRow[] }) {
  return (
    <div className="model-dist">
      {rows.map((row) => (
        <div className="model-row" key={row.name}>
          <span className="model-row__name">{row.name}</span>
          <span className="model-row__bar">
            <i style={{ width: `${row.percent}%`, background: row.gradient }} />
          </span>
          <span className="model-row__pct">{row.percent}%</span>
        </div>
      ))}
    </div>
  )
}
