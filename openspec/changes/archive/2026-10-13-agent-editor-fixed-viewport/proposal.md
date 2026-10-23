## Why

Agent 编辑页当前同时存在应用级滚动、配置表单滚动和调试消息滚动，父级高度链也不完整。随着系统提示词、工具/MCP/Skill 列表或调试消息增长，内容可能撑大页面、产生重复滚动条或造成横向溢出，影响编辑、保存和调试操作。现在需要明确编辑页的固定视口与滚动责任，使桌面端成为稳定的工作台，并保留移动端的可用性。

## What Changes

- 将 Agent 编辑页限定在应用主区域的可用视口内，桌面端不再因编辑内容增长而撑大页面。
- 桌面端固定编辑页工具栏和整体布局高度，配置导航保持可见，配置表单承担纵向滚动。
- 桌面端调试面板与配置区并排显示；仅调试消息列表滚动，调试输入区、用量和错误状态保持可见。
- 为编辑页各级 Flex/Grid 容器补充可收缩和宽度约束，避免长文本、长资源名称、JSON 或 Markdown 造成横向溢出。
- 移动端切换为适合窄屏的纵向页面滚动布局，同时保留调试消息列表和输入区的独立滚动/固定行为。
- 增加布局回归测试，覆盖内容增长、滚动容器职责、窄屏布局和横向溢出约束。

## Capabilities

### New Capabilities

无。

### Modified Capabilities

- `agent-editor-debug-workspace`: 修改 Agent 编辑器在桌面及窄屏视口下的尺寸约束、滚动容器和响应式布局要求。

## Impact

- 影响 `frontend/apps/web/src/pages/agent-editor.tsx`、`frontend/apps/web/src/features/agents/components/DebugPanel.tsx` 及全局布局样式 `frontend/apps/web/src/index.css`。
- 影响 Agent 编辑页现有前端测试，并需要补充布局行为相关测试；不改变 Agent API、调试 SSE 协议、数据模型或保存语义。
- 可能调整 `.app-main`、`.main-area` 等共享布局的高度约束，需回归普通页面、窄屏和主题样式。
