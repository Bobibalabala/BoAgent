import { useEffect, useRef, useState } from 'react'

export interface CountUpProps {
  /** 目标数值 */
  target: number
  /** 动画时长 ms，默认 1100 */
  duration?: number
  /** 起始延迟 ms，默认 250 */
  delay?: number
  /** 自定义 class */
  className?: string
}

/**
 * C 方案 count-up 数字动画
 * requestAnimationFrame + cubic ease-out (1-(1-p)^3)
 * locale 格式化整数
 *
 * ``target`` 变化（如重试后拿到新数据）会重置并重播，避免停在旧数值。
 */
export function CountUp({ target, duration = 1100, delay = 250, className }: CountUpProps) {
  const [display, setDisplay] = useState(0)
  const started = useRef(false)

  useEffect(() => {
    started.current = false
    const timer = setTimeout(() => {
      if (started.current) return
      started.current = true
      const start = performance.now()

      function tick(now: number) {
        const p = Math.min(1, (now - start) / duration)
        const eased = 1 - Math.pow(1 - p, 3)
        setDisplay(Math.round(target * eased))
        if (p < 1) requestAnimationFrame(tick)
      }

      requestAnimationFrame(tick)
    }, delay)

    return () => clearTimeout(timer)
  }, [target, duration, delay])

  return (
    <span className={className}>
      {display.toLocaleString()}
    </span>
  )
}
