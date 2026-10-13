import { useEffect } from 'react'

/**
 * C 方案入场动画 hook
 * 观察容器内所有 [data-rise] 元素，进入视口时加 .in 触发 rise 动画，
 * 并按索引设置 stagger 延迟。
 *
 * 用法：const containerRef = useRef(...); useRiseAnimation([deps])
 */
export function useRiseAnimation(deps: unknown[] = []) {
  useEffect(() => {
    const prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches

    const elements = Array.from(document.querySelectorAll<HTMLElement>('[data-rise]'))
    if (elements.length === 0) return

    if (prefersReduced) {
      // reduced-motion：直接显示，不加动画类
      elements.forEach((el) => el.classList.add('in'))
      return
    }

    elements.forEach((el, i) => {
      el.style.animationDelay = `${0.05 + i * 0.07}s`
    })

    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add('in')
            io.unobserve(entry.target)
          }
        })
      },
      { threshold: 0.1 }
    )

    elements.forEach((el) => io.observe(el))

    return () => io.disconnect()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)
}
