## Context

平台底层消息抽象已经将 assistant 文本与 reasoning 分离为 `content_delta` 和 `reasoning_delta`。Debug 前端的 `applyDebugEvent` 已能聚合 reasoning，并由 `DebugPanel` 以默认折叠的 disclosure 展示；正式对话复用同一消息状态聚合逻辑，但 `ChatPage` 当前隐藏 reasoning，且正式 SSE 路由只有在产生可见 assistant 文本时才转发 `message.delta`，因此 reasoning-only 增量会在服务端丢失。

本变更覆盖后端正式/Debug SSE 事件处理和前端正式/Debug 展示，不改变模型 provider 适配、Session/Turn 数据模型或历史上下文构建。项目已有对 reasoning 内容块的统一提取能力，本设计只消费该规范化结果。

## Goals / Non-Goals

**Goals:**

- 正式对话和 Debug 使用相同的 reasoning 可见性策略与 UI 语义。
- reasoning-only 流式片段能够抵达前端并被正确聚合。
- reasoning 始终作为独立消息段显示在对应 assistant 回答之前。
- reasoning 默认展开并实时显示，用户可以在输出过程中随时折叠；折叠状态由用户控制，不因后续流式增量自动重新展开。
- 仅展示 provider 返回的允许展示的 reasoning 摘要，不暴露私有原始推理。
- 不改变现有正式 Session/Turn 历史 answer，刷新后不恢复 thinking。

**Non-Goals:**

- 不改变各 provider 的 thinking 参数或模型配置。
- 不新增数据库字段、迁移、API endpoint 或 SSE envelope 字段。
- 不持久化 reasoning，也不把 reasoning 注入后续模型上下文。
- 不展示 provider 未标记为可展示的原始 chain-of-thought。
- 不重新设计 DebugPanel 的整体布局、工具卡片或滚动行为。

## Decisions

### 1. 沿用 `message.delta.reasoning_delta` 传输 reasoning

后端继续使用现有 `message.delta` 事件和 `reasoning_delta` 字段，不新增事件类型。正式路由在处理 message delta 时，必须独立判断允许展示的 reasoning；即使本次没有 `content_delta`，只要有允许展示的 reasoning，也要发送 message delta。这样可以保持 Debug、正式流和现有 SSE 解析器的协议一致。

备选方案是新增 `reasoning.delta` 事件，但会扩大协议、聚合器和兼容测试范围，且现有 Debug 聚合逻辑已经依赖 `message.delta.reasoning_delta`，收益不足。

### 2. 前端复用统一消息聚合逻辑

正式会话继续调用 `applyDebugEvent` 聚合事件，正式页面只调整 reasoning 的渲染，不再单独维护一套 thinking 状态。Debug 继续使用现有 `ReasoningDebugMessage`、消息 ID 和事件顺序规则，确保两条链路对 reasoning-only、文本与 reasoning 交错以及多轮消息的处理一致。

备选方案是在 `usePublishedSession` 中复制一套 reducer，会造成正式与 Debug 的事件语义逐渐分叉。

### 3. 默认展开并使用安全 Markdown 展示

正式页面采用与 DebugPanel 相同的可访问 disclosure 语义：reasoning 首次出现时默认展开，输出过程中用户可随时点击折叠或重新展开；组件通过本地状态保留用户选择，不因后续 reasoning 增量自动改变展开状态。控件提供 `aria-expanded`、`aria-controls`，内容通过现有 `MarkdownContent` 渲染，禁止执行原始 HTML。

备选方案是默认折叠，但会让用户在模型已经产生 thinking 时无法直接看到过程，降低流式输出的反馈价值。

### 4. reasoning 不进入持久化数据

后端继续只聚合普通 assistant 文本和工具调用写入 `answer`。reasoning 只存在于本次 SSE 消费期间的前端内存状态；历史恢复函数继续只恢复 query 与 answer 文本。这样避免把 provider thinking 内容带入数据库、历史上下文或后续请求，也保持现有数据结构兼容。

### 5. 允许展示边界由规范化事件层负责

下游路由和 UI 不直接读取 provider-specific 字段。只有已经由平台消息转换层规范化为 `reasoning_delta`、且被运行时策略认定为允许展示的内容，才可进入公共 SSE。若某 provider 返回不可展示或未识别的 reasoning，转换层应保持为空，前端不得自行猜测或从普通文本中提取 thinking 标签。

## Risks / Trade-offs

- [Risk] 某些 provider 只返回私有 reasoning 或返回格式不完整，用户可能看不到 thinking。→ [Mitigation] 保持平台消息转换层的 provider-specific 识别与安全边界；前端不伪造 reasoning。
- [Risk] 正式流的 reasoning-only 事件修改可能影响现有 answer 文本抑制逻辑。→ [Mitigation] 将 reasoning 转发判断与普通文本/Skill 协议过滤分离，并增加 reasoning-only 与交错事件测试。
- [Risk] reasoning 内容较长会增加 SSE 和浏览器内存占用。→ [Mitigation] 沿用当前单轮内存聚合和折叠展示，不持久化；后续可单独评估长度上限。
- [Risk] 两条 UI 链路未来可能再次出现样式差异。→ [Mitigation] 共享 `ReasoningMessage` 或等价展示组件，并用正式页面与 DebugPanel 的行为测试锁定默认折叠及可访问属性。

## Migration Plan

无需数据库迁移或历史数据回填。部署后，新产生的正式和 Debug 流会按新规则转发并展示允许的 reasoning；已有 Session/Turn 历史保持原样。若需要回滚，只需回滚后端 reasoning-only 转发和前端展示代码，不影响已持久化的 query/answer 数据。

## Open Questions

无。已确定只显示允许展示的 reasoning 摘要，默认折叠，且不持久化 thinking 历史。
