## Why

当前 `apps/web` 使用 shadcn/ui 默认的紫色主色 + 6px 小圆角 + 平面灰阶风格，被评价为"太过老套、AI 味道重"。经对比多个设计方向，确定采用 `frontend/demo/index-v2.html` 的 **C 方案（质感派）**：玻璃拟态 + aurora 光斑 + bento 布局 + 强动效，并配套一套暗/亮双主题。需要把这套已验证的视觉语言从单文件 demo 正式落地到生产前端，替换掉过时的 token 与布局风格。

## What Changes

- **重定义设计 token**：主色从紫色 `hsl(262,83%,58%)` 改为 teal `#2dd4bf`（暗）/ `#0d9488`（亮），圆角从 6px 提升为 20px（卡片）/ 14px（小卡）/ 999px（徽章），新增玻璃、光晕、噪点、鼠标跟随光晕等质感变量。
- **新增 aurora 背景层**：固定定位的网格 + 3 个漂移光斑 + SVG 噪点，作为全局背景装饰。
- **暗/亮双主题完整调色**：亮主题不是简单反色，而是换一套质感逻辑（磨砂白玻璃、蓝灰真实投影、去发光、粉彩光斑），两套 token 通过 CSS 变量驱动组件自动切换。
- **侧栏改造**：可收缩（248px ↔ 72px），收缩态只显示图标 + hover tooltip；分隔线用伪元素绘制，在按钮处形成凹陷缺口；收缩按钮始终骑在分隔线上、随状态翻转箭头方向。
- **新增 dashboard 视觉组件**：bento 统计网格（含跨列大卡、conic 进度环、sparkline）、玻璃 Agent 卡片（顶部反光、鼠标光晕、状态呼吸点）、count-up 数字、入场上升动画。
- **字体调整**：标题 Space Grotesk，正文 Inter，等宽 JetBrains Mono。
- **性能与降级**：backdrop-filter 与多光斑在低端设备可能掉帧，提供降级策略；尊重 `prefers-reduced-motion`。

## Capabilities

### New Capabilities
- `glass-dashboard-components`: C 方案的 dashboard 级视觉组件——bento 统计网格、玻璃 Agent 卡片、鼠标跟随光晕、count-up 数字、状态呼吸点、入场动画的视觉与交互规范。

### Modified Capabilities
- `theme-system`: 主色由紫色改为 teal；圆角由 6px 改为 20/14/999px；新增玻璃拟态、aurora 光斑、噪点、发光/阴影、动效等 token；暗/亮双主题各自完整调色（亮主题采用磨砂白玻璃 + 蓝灰投影 + 去发光的独立质感逻辑）。
- `layout-foundation`: 侧栏从静态占位改为可收缩（带凹陷分隔线按钮 + 收缩态 tooltip）；新增全局 aurora 背景层；主区居中加宽（max-width 1440px）；页头新增 eyebrow 指示点与渐变标题。

## Impact

- **样式层**：`frontend/apps/web/src/index.css`（token 重写、背景层、字体、滚动条、selection）。
- **布局组件**：`components/layout/AppSidebar.tsx`（可收缩 + 凹陷分隔线 + tooltip）、`AppHeader.tsx`（eyebrow/渐变标题）、`AppLayout.tsx`（背景层挂载 + 主区居中）、`ThemeToggle.tsx`（亮/暗切换）。
- **UI 组件**：`components/ui/button.tsx`（新增 ghost/primary 玻璃与发光态）、`card.tsx`、`badge.tsx`（状态呼吸点）。
- **页面**：`pages/agents.tsx` 等列表页采用 bento + 玻璃卡片视觉；`index.tsx` 首页 dashboard。
- **依赖**：Google Fonts（Space Grotesk / JetBrains Mono），需预连与 fallback；无新增运行时库。
- **不影响**：后端 API、路由结构、鉴权、`agent-management-ui` 的功能型需求（搜索/分页/状态）保持不变，仅视觉层重构。
