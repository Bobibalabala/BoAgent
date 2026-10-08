## Why

Agent 编辑器已经具备配置与流式调试能力，但当前配置导航会随编辑区域滚动，布局在桌面端存在较大无效留白；Thinking、首 token 等待状态和思考过程的交互也不够直观。调试消息仅以纯文本呈现，用户难以阅读结构化回答，因此需要集中优化编辑与调试工作区的效率、反馈和可读性。

## What Changes

- 优化 Agent 编辑器桌面布局，使配置导航固定在编辑器内部、配置内容独立滚动，并减少导航与表单之间的无效空白。
- 将 Thinking 启用控件改为现有 Switch 组件，并在关闭 Thinking 时明确处理强度选择状态。
- 为新建 Agent 填充中文系统提示词基础模板，同时保证编辑已有 Agent 时不覆盖服务端内容。
- 在调试流收到首个正文或思考增量前，显示带可访问文本的动态循环加载图标。
- 调整思考过程与正式 AI 输出的消息顺序，使思考过程位于对应输出之前，并使用 ChevronRight/ChevronDown 表达折叠与展开状态。
- 为 AI 正式消息和思考过程增加安全的 Markdown/GFM 渲染，不执行模型输出中的原始 HTML。
- 增加上述行为的前端单元测试和组件交互测试，并更新前端依赖锁文件。

## Capabilities

### New Capabilities
- `agent-editor-ux`: Agent 编辑器的固定导航、紧凑布局、Thinking 开关和新建 Agent 系统提示词默认模板。
- `agent-debug-message-presentation`: 调试工作区的首 token 加载反馈、思考过程排序与折叠交互、Markdown/GFM 消息渲染。

### Modified Capabilities
- `agent-editor-debug-workspace`: 修改调试消息的展示顺序、等待状态和可读性要求，同时保持流式聚合、独立滚动和会话协议不变。
- `agent-management-ui`: 修改 Agent 编辑器的桌面布局、Thinking 控件及新建表单默认值要求。

## Impact

- 影响 `frontend/apps/web/src/pages/agent-editor.tsx`、Agent store、调试状态聚合和 `DebugPanel` 渲染组件。
- 前端新增 `react-markdown` 与 `remark-gfm` 精确版本依赖，并更新 `frontend/pnpm-lock.yaml`。
- 不改变后端 API、SSE 事件协议、会话标识生成规则或已保存 Agent 的数据结构。
- 需要补充前端 Vitest/Testing Library 测试，并通过 TypeScript 构建和现有测试套件。
