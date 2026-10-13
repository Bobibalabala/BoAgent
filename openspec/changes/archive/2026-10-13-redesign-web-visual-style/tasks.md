## 1. 阶段一：设计 Token 与背景层（骨架）

- [x] 1.1 在 `frontend/apps/web/src/index.css` 定义 C 方案 CSS 变量族（`:root` 暗 / `.light` 亮），包含 `--bg`、`--bg-2`、`--fg*`、`--teal`、`--cyan`、`--violet`、`--amber`、`--rose`、`--glass*`、`--card-shadow`、`--blob-opacity`、`--noise-opacity`、`--grid-line`、`--radius*`
- [x] 1.2 用 Tailwind v4 `@theme inline` 将新变量桥接到 shadcn 的 `--color-*` token，保证未改造的 `ui/` 组件不崩样式
- [x] 1.3 引入 Google Fonts（Space Grotesk / Inter / JetBrains Mono），在 `index.html` 加 `preconnect` + `display=swap`，更新 `body`/`h*` 字体栈与 fallback
- [x] 1.4 更新滚动条、`::selection`、`focus-visible` 样式匹配 C 方案
- [x] 1.5 新增 `components/ui/aurora-bg.tsx`：固定层（grid + 3 blobs + noise），`aria-hidden`、`pointer-events-none`、`z-0`
- [x] 1.6 在 `index.css` 写 blob drift / pulse / rise keyframes
- [x] 1.7 加 `@media (prefers-reduced-motion)` 关闭动画；加 `@supports not (backdrop-filter)` 玻璃降级为实色

## 2. 阶段二：布局组件

- [x] 2.1 `AppLayout.tsx`：挂载 `AuroraBg`，内容层升 `z-10`，主区 `max-width: 1440px; margin: 0 auto; padding: 28px 40px 60px`
- [x] 2.2 `AppLayout.tsx`：调整网格为 `grid-template-columns: auto 1fr`，移除旧 `flex h-screen` 的 header 独占行结构，使侧栏贯通全高
- [x] 2.3 `AppSidebar.tsx`：玻璃背景（`rgba(10,14,22,.55)` + `backdrop-filter: blur(18px) saturate(140%)`），宽度过渡 `width .25s cubic-bezier(.4,0,.2,1)`，`overflow: visible`
- [x] 2.4 `AppSidebar.tsx`：实现收缩状态（局部 `useState` + `is-collapsed` class），248px ↔ 72px
- [x] 2.5 收缩态隐藏文字：`.brand-name`/`.nav-label`/`.nav-text`/`.who`/`.role` → `opacity:0; width:0; overflow:hidden`；badge `display:none`；nav-item 居中
- [x] 2.6 收缩态 tooltip：nav-item 加 `data-tooltip`，`::after` 渲染标签，hover 于 `left: calc(100% + 12px)` 淡入右移
- [x] 2.7 凹陷分隔线：`.sidebar { border-right: none }` + `::before`（1px，右缘）+ `clip-path: polygon(...)` 在 `50% ± 28px` 切缺口
- [x] 2.8 收缩按钮：Element Plus `DArrowLeft` SVG，`position:absolute; top:50%; right:-10px`（两态同位），hover 变 foreground，收缩时 `rotate(180deg)`
- [x] 2.9 `AppSidebar.tsx`：nav-item 样式对齐 C 方案（active 左 3px teal 指示条 + 渐变背景，hover 玻璃）
- [x] 2.10 `AppHeader.tsx`：玻璃 header（`blur`）+ 品牌渐变 mark；如页头移入页面内则确认 brand/登出/ThemeToggle 落位不重复
- [x] 2.11 `ThemeToggle.tsx`：确保暗/亮切换驱动 `.light`/`.dark` 变量集，图标对齐 C 方案
- [x] 2.12 响应式：`<768px` 隐藏侧栏、`768–1024px` 自动收缩图标态

## 3. 阶段三：Dashboard 视觉组件

- [x] 3.1 `components/ui/glass-card.tsx`：玻璃面板 + 顶部 `::before` 高光线 + hover 边框/位移 + 鼠标光晕 `::after`（`--mx/--my`）
- [x] 3.2 `components/ui/stat-card.tsx`：label / value（Space Grotesk 大数值）/ delta（up=teal、down=rose），支持 `wide` / `tall` 跨列跨行
- [x] 3.3 `StatCard` 变体：conic 进度环、sparkline 柱组、模型分布进度行
- [x] 3.4 `components/ui/count-up.tsx`：`requestAnimationFrame` + `1-(1-p)^3` 缓动，250ms 起始延迟，locale 格式化
- [x] 3.5 鼠标光晕 hook（`useMouseGlow`）：`pointermove` 写 `--mx/--my`，`GlassCard`/`StatCard` 复用
- [x] 3.6 入场动画：`data-rise` + IntersectionObserver（threshold 0.1）加 `.in`，stagger delay
- [x] 3.7 `ui/badge.tsx`：状态徽章 live/idle/warn，live 呼吸点（dark 发光 / light 去 glow）
- [x] 3.8 `ui/button.tsx`：新增/对齐 `ghost`（玻璃）与 `primary`（发光渐变）变体，圆角 12px、高 40px
- [x] 3.9 `ui/input.tsx`：圆角/边框对齐 C 方案（glass-border）

## 4. 阶段四：页面落地

- [x] 4.1 `pages/index.tsx`：应用 bento 统计网格 + aurora，页面头部 eyebrow + 渐变标题
- [x] 4.2 确认统计数据来源（运行中 Agent 数、今日调用、平均延迟、模型分布）：有 metrics API 用之，否则前端由列表推导（见 design Open Question）
- [x] 4.3 `pages/agents.tsx`：列表改用 `GlassCard` 网格；`AgentList` 卡片视图套玻璃卡 + 状态徽章 + tag pills + count-up
- [x] 4.4 `pages/agents.tsx`：页头 eyebrow + 渐变标题；保留搜索/分页/视图切换功能逻辑不变
- [x] 4.5 models / tools / mcps 页面：至少继承新 token 与卡片容器，视觉不割裂（深度改造可留后续）

## 5. 测试

- [x] 5.1 `AppSidebar` 收缩：渲染断言点击后含 `is-collapsed`，展开/收缩宽度类切换；tooltip `data-tooltip` 存在
- [x] 5.2 `ThemeToggle`：切换后主题类/属性变更并持久化（沿用现有 ThemeProvider 测试基线）
- [x] 5.3 `CountUp`：给定 target，动画结束后文本等于 locale 目标值（fake timers）
- [x] 5.4 `GlassCard` / `StatCard`：快照或类名断言包含玻璃与跨列修饰；reduced-motion 下不加动画类
- [x] 5.5 运行 `pnpm -C frontend test`（vitest）确保既有用例（agents.test / login.test / model-admin.test 等）不因视觉改造而失败
- [x] 5.6 手工核对 `prefers-reduced-motion` 与 `@supports not (backdrop-filter)` 降级表现

## 6. 验收与文档

- [x] 6.1 运行前端 lint / typecheck / build（`pnpm -C frontend build`）通过
- [x] 6.2 对比 `frontend/demo/index-v2.html` 逐屏核对暗/亮双主题观感
- [x] 6.3 更新 `docs/frontend-setup.md` / `docs/tailwind-v4.md` 如涉及 Tailwind v4 配置注意事项
- [x] 6.4 在 `frontend/demo/README.md` 记录 index-v2.html 作为设计基准与双主题说明