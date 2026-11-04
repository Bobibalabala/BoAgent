import { useEffect, useState } from 'react'

/**
 * 观察一组 id 对应的元素在滚动容器内的位置，返回当前激活的 id。
 * 用于表单分区导航的滚动高亮。
 *
 * - 激活规则：取顶部穿过 (rootTop + offset) 的最后一个区块；
 * - 容器滚动 / 窗口尺寸变化时重算。
 */
export function useSectionSpy(ids: string[], root: HTMLElement | null, offset = 140): string {
  const [activeId, setActiveId] = useState(ids[0] ?? '')

  useEffect(() => {
    if (!root || ids.length === 0) return
    const sections = ids
      .map((id) => document.getElementById(id))
      .filter((el): el is HTMLElement => Boolean(el))
    if (sections.length === 0) return

    const pickActive = () => {
      const rootRect = root.getBoundingClientRect()
      const current = sections.reduce<string>((acc, el) => {
        const rect = el.getBoundingClientRect()
        if (rect.top - rootRect.top <= offset) return el.id
        return acc
      }, sections[0].id)
      setActiveId(current)
    }

    pickActive()
    root.addEventListener('scroll', pickActive, { passive: true })
    window.addEventListener('resize', pickActive)
    return () => {
      root.removeEventListener('scroll', pickActive)
      window.removeEventListener('resize', pickActive)
    }
    // ids 内容由调用方常量维护，依赖 join 后的串即可
  }, [ids.join(','), root, offset]) // eslint-disable-line react-hooks/exhaustive-deps

  return activeId
}
