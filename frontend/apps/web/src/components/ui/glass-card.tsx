import { forwardRef, type HTMLAttributes } from 'react'

import { useMouseGlow } from '@/hooks/useMouseGlow'
import { cn } from '@/shared/utils/cn'

export interface GlassCardProps extends HTMLAttributes<HTMLDivElement> {
  /** 是否启用入场动画（data-rise + useRiseAnimation 触发 .in） */
  rise?: boolean
  /** hover 抬升幅度：lift=大卡抬升，stat=统计卡轻抬升，none=不抬升 */
  hover?: 'lift' | 'stat' | 'none'
}

/**
 * C 方案玻璃面板卡片
 * 顶部高光线 ::before + hover 边框/位移 + 鼠标光晕 ::after
 */
export const GlassCard = forwardRef<HTMLDivElement, GlassCardProps>(
  ({ className, rise, hover = 'lift', ...props }, ref) => {
    const handlePointerMove = useMouseGlow()

    return (
      <div
        ref={ref}
        data-rise={rise ? '' : undefined}
        className={cn(
          'glass-card',
          hover === 'lift' && 'glass-card--lift',
          hover === 'stat' && 'glass-card--stat',
          className
        )}
        onPointerMove={handlePointerMove}
        {...props}
      />
    )
  }
)
GlassCard.displayName = 'GlassCard'
