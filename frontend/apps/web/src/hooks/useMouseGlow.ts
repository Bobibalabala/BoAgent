import { useCallback } from 'react'

/**
 * C 方案鼠标跟随光晕 hook
 * 在 pointermove 时更新元素的 --mx / --my CSS 变量，
 * 配合 .glass-card::after / .stat::after 的 radial-gradient 实现光晕效果。
 */
export function useMouseGlow() {
  const handlePointerMove = useCallback((e: React.PointerEvent<HTMLElement>) => {
    const el = e.currentTarget
    const rect = el.getBoundingClientRect()
    el.style.setProperty('--mx', `${e.clientX - rect.left}px`)
    el.style.setProperty('--my', `${e.clientY - rect.top}px`)
  }, [])

  return handlePointerMove
}
