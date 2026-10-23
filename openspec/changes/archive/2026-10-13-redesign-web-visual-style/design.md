## Context

`apps/web` 当前是 shadcn/ui 骨架 + 默认紫色主题 + 6px 圆角 + 平面灰阶，配色与质感偏"模板感"。用户在 `frontend/demo/` 下通过三版原型对比（A 极简 / B 品牌 / C 质感派 / C2 cal.com 风），最终选定 `index-v2.html`（C 方案 + 调优 + 亮暗双主题）。

现有代码结构（已探明）：
- `index.css`：`@theme inline` + HSL CSS 变量，`:root`(亮) / `.dark`(暗) 双套；字体 DM Sans + Space Grotesk(标题)。
- `AppLayout.tsx`：`flex h-screen flex-col`，header + sidebar + `main > container py-6`。
- `AppSidebar.tsx`：`w-64 border-r`，纯 NavLink 列表，**无收缩能力**。
- `AppHeader.tsx`：顶部 `h-14` 玻璃 header，含品牌 + ThemeToggle + 登出。
- `ThemeToggle.tsx`：基于 `useTheme()` 的 shadcn Button。
- `ui/button.tsx`：cva 变体，`rounded-md`，6 个 variant。
- `pages/agents.tsx`：`max-w-7xl space-y-5`，`<h1 className="text-2xl font-semibold">`，功能完备（搜索/分页/视图切换）。

**约束**：无新增运行时依赖；不改动后端 API、路由与鉴权；必须保持亮/暗双主题并尊重 `prefers-reduced-motion`。

## Goals / Non-Goals

**Goals:**
- 把 C 方案的视觉语言（玻璃拟态、aurora 背景、bento、强动效、teal 主色、20px 圆角）完整落地到生产前端。
- 亮/暗双主题各自达到 demo 中的观感，切换零重排。
- 侧栏可收缩、收缩态 tooltip、凹陷分隔线按钮与 demo 一致。
- 提供可复用的 bento / 玻璃卡片 / 状态徽章 / count-up 组件，供各列表页与首页复用。
- 性能可控：低端设备降级、`prefers-reduced-motion` 生效。

**Non-Goals:**
- 不改功能需求（搜索、分页、状态、鉴权逻辑）。
- 不引入 CSS-in-JS 或新 UI 库（保留 shadcn/Tailwind v4 技术栈）。
- 不做移动端侧栏抽屉（保持 `hidden md:block`，沿用现状）。
- 不改 `docs/stack.md` 的选型（技术栈不变）。

## Decisions

### D1. 质感变量用 CSS 变量而非 Tailwind `@theme` token
**选择**：在 `index.css` 定义独立 CSS 变量族（`--glass`、`--glass-border`、`--blob-opacity`、`--card-shadow`、`--radius-*`、`--teal` 等），保留 shadcn 的 HSL token 供 `ui/` 组件使用，两者通过 `@theme inline` 桥接。

**理由**：玻璃/光晕/噪点这类**半透明叠加** token 无法用 HSL 三元组表达（需要 rgba + blur 半径组合）；独立变量让 `.dark` 与亮色两套覆盖只需一个 class。替代方案是全部写 Tailwind arbitrary value，代价是每个组件重复长串 rgba，不可维护。

### D2. aurora 背景层挂在 AppLayout 而非 CSS `body::before`
**选择**：`<div className="aurora-layer" aria-hidden>` 绝对/固定定位，内含 grid / 3 blobs / noise，作为 AppLayout 的第一个子元素。

**理由**：DOM 元素可被 `@media (prefers-reduced-motion)` 和低端设备降级逻辑直接控制（可整层 `display:none`），纯 CSS 伪元素做不到"运行时降级"。定位用 `fixed` + `pointer-events-none` + `z-0`，内容层 `z-10`。

### D3. 亮主题独立调色，不做简单反色
**选择**：`:root`(亮) 与 `.dark`(暗) 各自定义完整变量集，亮色采用：磨砂白玻璃 `rgba(255,255,255,.62~.85)`、蓝灰双层投影、teal 压深至 `#0d9488`（保证 4.5:1）、aurora 降至 0.22 并置于玻璃**后**层、噪点 1.5%、所有 glow 去除。

**理由**：暗色质感依赖"白雾喷黑底"，亮色必须换成"磨砂白片浮彩底"，反色会让玻璃消失、发光在浅底上像渲染错误。替代方案是 `filter: invert()` 或 CSS `light-dark()`，前者破坏所有图片与品牌色，后者无法表达磨砂白玻璃的层数。

### D4. 侧栏收缩状态用 CSS class + `data-collapsed` 属性，不引 Zustand
**选择**：`AppSidebar` 内部 `useState` 控制，映射到 `<aside className={cn('sidebar', collapsed && 'is-collapsed')}>`；收缩时通过 CSS 隐藏文字（`width:0; opacity:0`），tooltip 用 `data-tooltip` + `::after`。

**理由**：收缩是**纯视觉局部状态**，不进 URL 也不需跨组件共享；引全局 store 会污染持久化与 hydration。CSS 过渡宽度即可获得 demo 中的流线动画，无需 JS 逐帧。

### D5. 凹陷分隔线用伪元素 + `clip-path`
**选择**：侧栏自身 `border-right: none`，改由 `::before`（1px 宽、绝对定位在右缘）绘制，`clip-path: polygon(...)` 在按钮高度处（`50% ± 28px`）切出缺口；按钮 `position:absolute; right:-10px`（宽度 20px）骑在缺口上，**两态位置不变**，仅 SVG `rotate(180deg)`。

**理由**：让"线"和"按钮"视觉上成为一体——缺口即凹陷。按钮若跟随状态左右移动，用户感知为两个独立元素；始终骑线 + 只翻箭头，边界在切换中保持连续。`overflow: visible` 是必要条件，否则绝对定位按钮会被裁切。

### D6. bento 与玻璃卡片做成 `ui/` 组件而非页面内联
**选择**：新增 `components/ui/glass-card.tsx`、`components/ui/stat-card.tsx`、`components/ui/aurora-bg.tsx`、`components/ui/count-up.tsx`。

**理由**：多页面（agents / models / tools / mcps / 首页）复用；`count-up` 需要 `requestAnimationFrame` + `IntersectionObserver`，放组件内自封装，页面只传 `target`。

### D7. 性能降级
**选择**：
- `@media (prefers-reduced-motion: reduce)` 全局关动画/过渡（现状已有，强化覆盖 aurora）。
- `@supports not (backdrop-filter: blur(1px))` → 玻璃降级为不透明 `var(--bg-2)` + 边框。
- 低端降级：aurora 层 blur 从 80px 降到 40px + opacity 减半，由 `@media (max-resolution: 1.5dppx)` 近似判断不可靠，改用**运行时探测**：`window.matchMedia('(prefers-reduced-transparency)')` 命中时整层 `opacity:.4`。

**理由**：CSS 无法可靠探测 GPU 性能；`prefers-reduced-transparency` 是标准媒体查询，能覆盖对毛玻璃敏感/低端设备用户。

## Risks / Trade-offs

- **[backdrop-filter 性能]** 大量玻璃卡片 + aurora 模糊在低端设备掉帧 → 玻璃卡片限制同屏数量，aurora 用 `will-change: transform` 仅动画 transform（不动画 filter），`@supports` 降级为实色。
- **[长列表 + blur]** Agent 列表每张卡都 `backdrop-filter: blur(14px)`，滚动时开销大 → 列表项**只保留 hover 时的光晕与边框变化**，常驻态去掉 backdrop-filter，仅统计卡与页头保留。
- **[亮色对比度]** teal `#0d9488` 在白底上作小字可能不足 4.5:1 → 亮色下正文强调色一律用 `--fg`，teal 仅用于图标/边框/大数值；`--teal-deep #0f766e` 备用于小字。
- **[字体加载]** Google Fonts 在国内可能超时 → `display=swap` + 完整 fallback 栈（`system-ui, -apple-system`），FOO 期间布局不跳动（`size-adjust` 不做，靠 fallback 度量接近）。
- **[改造面广]** index.css + 4 个 layout 组件 + ui 组件 + 多个页面 → 分阶段：先 token + 背景 + layout（视觉骨架），再组件，再页面；每阶段可独立验收与回滚。
- **[shadcn 组件观感割裂]** 未改造的 `dialog/input/switch/textarea` 仍是旧风格，与新卡片并排显旧 → 本次至少把 `input/button/card/badge` 对齐，其余留待后续变更，但需保证圆角与边框色已统一（不割裂）。

## Migration Plan

1. **阶段一（骨架）**：`index.css` 双主题 token 重写 + aurora 背景层 + 字体/滚动条/selection。风险最低，可独立回滚（单文件还原）。
2. **阶段二（布局）**：`AppLayout` / `AppSidebar`（收缩 + 凹陷线）/ `AppHeader` / `ThemeToggle`。纯前端局部状态，无数据迁移。
3. **阶段三（组件）**：新增 `glass-card/stat-card/count-up/aurora-bg`，对齐 `ui/button|input|badge`。
4. **阶段四（页面）**：`pages/index.tsx`（bento dashboard）、`pages/agents.tsx`（玻璃卡片网格 + count-up 统计）。

**回滚**：无数据迁移、无 API 变更、无新依赖，逐阶段 git revert 即可。无 DB / 无 API 兼容性问题。

## Open Questions

- 是否需要保留 shadcn 的 HSL token 兼容层，还是直接破坏式替换为新变量？（倾向：保留，避免 `ui/` 未改造组件立即崩样式）
- 登录/注册页（`login.tsx` / `register.tsx`）是否本次一并改造，还是留到后续？（倾向：留后续，本次只改登录后的应用外壳）
- 首页 dashboard 的统计数字（运行中 Agent / 调用量）目前后端是否有对应聚合接口？若无，是否先用列表数据前端推导？（需确认是否有 metrics API）