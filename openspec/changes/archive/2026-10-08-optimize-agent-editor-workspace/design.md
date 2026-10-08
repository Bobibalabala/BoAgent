## Context

Agent 编辑器当前由 `agent-editor.tsx` 负责配置表单和三栏相关布局，`stores.ts` 提供表单默认值，`DebugPanel.tsx` 负责消息展示，`useDebugSession.ts` 负责 SSE 事件聚合。已有调试工作区规格要求配置和调试状态相互独立、调试输入框固定在面板底部、窄屏可用，并要求 reasoning 默认折叠。

本变更只优化前端表现和交互。前端继续使用 React 18、TypeScript、Tailwind CSS、Radix/shadcn 组件和 lucide-react；不修改后端 SSE 事件、session_id 规则、Agent API 或持久化模型。

## Goals / Non-Goals

**Goals:**

- 在桌面端建立紧凑且可独立滚动的配置编辑工作区，配置导航固定在编辑器内部。
- 复用现有 Switch 实现 Thinking 开关，并保持现有 `model_config.thinking` 数据结构。
- 只为新建 Agent 提供中文系统提示词模板，避免覆盖已有 Agent 的服务端值。
- 在调试首个正文或 reasoning 增量到达前提供明确的动态等待反馈。
- 将 reasoning 排到对应 assistant 消息之前，并提供语义正确、可访问的折叠交互。
- 使用安全的 Markdown/GFM 渲染提升 AI 消息可读性，并禁止原始 HTML 执行。
- 为行为变化增加可重复的状态、组件和页面测试。

**Non-Goals:**

- 不改变后端事件协议、流式事件字段、运行时 reasoning 生成或模型供应商参数。
- 不把 reasoning 合并进正式回答的数据字段。
- 不增加富文本编辑器、用户自定义 Markdown 扩展或原始 HTML 支持。
- 不重新设计全局 AppLayout、全局主题或移动端主导航。
- 不在本变更中接入工具、MCP、Skill 资源 API。

## Decisions

### 1. 在编辑器内部拆分滚动边界

保留页面头部和配置/调试的并排结构。桌面端配置区域使用内部 grid：导航列设为 sticky，表单列拥有唯一的垂直滚动容器；调试区域继续保持自己的 viewport 和固定 composer。通过收紧页面最大宽度、导航列宽和列间距减少空白，窄屏仍切换为纵向布局。

选择这种方式而不是把导航固定到浏览器视口，是为了避免与全局 Header、AppLayout 滚动容器发生层级和遮挡冲突，也能保持每个工作区的独立滚动。

### 2. 复用 Radix Switch，不引入新的表单模型

在编辑页使用现有 `components/ui/switch.tsx`，以受控 `checked`/`onCheckedChange` 写入 `model_config.thinking.enabled`。关闭时禁用强度选择，并保留已有 effort 值，重新开启时不会意外丢失用户选择；运行时仍由已有后端配置语义决定是否启用。

不使用自定义 CSS checkbox，因为项目已经有可访问的 Radix Switch 封装，复用可保持焦点、键盘和主题行为一致。

### 3. 区分新建默认值和服务端编辑值

定义中文系统提示词模板常量。新建页面初始化 `agentToValues()` 时使用模板；加载已有 Agent 时使用 `agentToValues(agent)` 的服务端 prompt，即使其 system 为 null 也不填充模板。模板只属于前端创建体验，不作为后端默认值写入 API 或改变旧数据。

### 4. 以消息内容判断首 token 等待状态

不新增后端事件。调试面板根据 `session.isRunning` 和当前运行后是否已有非空 assistant/reasoning 内容判断是否处于首 token 等待阶段。等待状态在消息区域内显示 `LoaderCircle`，收到任一有效增量后消失；已有空 assistant 占位不再额外显示重复的“正在生成”文本。

这避免增加状态字段和协议耦合，同时保留取消、失败和终止事件的现有处理。

### 5. 在 reducer 中按 assistant 归属插入 reasoning

reasoning 事件仍使用 `${messageId}:reasoning` 的独立消息 ID和 `collapsed` 字段。首次收到 reasoning 时，在对应 assistant 消息索引之前插入；后续 delta 只更新该 reasoning 消息。若 assistant 尚未存在，则先创建 assistant 占位，再插入 reasoning。这样不改变消息类型，却确保展示顺序稳定。

组件以 `collapsed` 作为初始折叠状态，并用本地状态承载用户当前展开/收起操作。折叠按钮使用 `ChevronRight`（收起）和 `ChevronDown`（展开），设置 `aria-expanded` 与 `aria-controls`。

### 6. 使用 react-markdown + remark-gfm 的安全渲染

新增精确版本的 `react-markdown` 和 `remark-gfm`。AI 与 reasoning 文本通过一个轻量 Markdown 展示组件渲染；不启用 `rehype-raw`，使模型返回的 HTML 不会被当作 DOM 执行。代码块通过 Tailwind 类名实现可横向滚动，链接保留可见焦点状态。

选择成熟 Markdown 渲染器而不是手写正则，是为了正确处理列表、代码围栏、表格和流式不完整 Markdown；不额外引入高亮库，控制依赖和 bundle 变化。

### 7. 依赖和测试策略

依赖通过前端 workspace 的 pnpm 更新，并保持精确版本。新增测试覆盖 reducer 顺序、模板默认值、页面 Switch、首 token loading、折叠 aria 状态和 Markdown 结构渲染；纯 Tailwind 视觉细节通过构建验证，不依赖脆弱的像素快照。

## Risks / Trade-offs

- [流式 Markdown 在代码围栏未闭合时会短暂重排] → 允许 Markdown 渲染器按增量重新解析，并测试不完整 Markdown 不抛异常；不引入过早缓存。
- [reasoning 事件可能先于 message.started 到达] → reducer 先创建对应 assistant 占位，再插入 reasoning，并为这种事件顺序增加测试。
- [固定导航在较矮视口中可能遮挡内容] → sticky 顶部偏移与页面 Header 对齐，配置表单仍允许独立滚动；验证窄屏和键盘焦点路径。
- [Switch 关闭后保留 effort 可能让用户误解] → 强度控件置为 disabled 并显示当前无效状态；重新开启时恢复此前选择。
- [Markdown 依赖增加 bundle 体积] → 仅引入 `react-markdown` 与 `remark-gfm`，不引入原始 HTML或高亮插件，并通过生产构建验证。
- [服务端已有空 system prompt 的 Agent 不再看到模板] → 这是有意的数据保真行为；模板只适用于新建表单，避免编辑时静默修改已保存配置。

## Migration Plan

1. 在前端 workspace 添加依赖并实现组件、状态聚合和页面调整。
2. 运行前端测试与 TypeScript/Vite 构建。
3. 发布前端静态资源即可，无数据库迁移、后端部署或 SSE 协议迁移。
4. 如需回滚，恢复前端构建版本即可；已保存的 Agent 数据和 API 兼容，不需要数据回滚。

## Open Questions

- 当前需求已确定使用中文通用系统提示词模板，无待决的产品问题。
