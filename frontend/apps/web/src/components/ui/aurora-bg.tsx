/**
 * AuroraBg — C 方案固定背景装饰层
 * 网格 + 3 个漂移光斑 (teal/violet/cyan) + SVG 噪点
 * 纯视觉装饰，不响应交互。
 */
export function AuroraBg() {
  return (
    <div
      className="aurora-bg"
      aria-hidden="true"
    >
      {/* 网格底纹 */}
      <div className="aurora-grid" />

      {/* 漂移光斑 */}
      <div className="aurora-blob aurora-blob-teal" />
      <div className="aurora-blob aurora-blob-violet" />
      <div className="aurora-blob aurora-blob-cyan" />

      {/* SVG 噪点 */}
      <div className="aurora-noise" />
    </div>
  )
}
