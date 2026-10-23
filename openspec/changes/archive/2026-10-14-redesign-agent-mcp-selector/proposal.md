## Why

Agent 编辑器当前已经支持 MCP 绑定和工具白名单，但 MCP 列表没有搜索能力，工具选择也嵌在页面内，用户在多个 MCP 或较长工具目录中难以定位和确认配置。现在优化选择器交互，可以让 MCP 绑定、实时工具发现和 `allowed_tools` 白名单在编辑态更清晰，同时保持现有后端契约和 Agent 保存流程不变。

## What Changes

- 在 Agent 编辑器的 MCP 区域增加 MCP 搜索，可按名称、namespace 或描述筛选 MCP。
- 将 MCP 列表改为明确的可勾选绑定列表，显示已选择、不可用和空结果状态。
- 点击已选或待选 MCP 时打开工具选择浮窗；首次绑定默认使用 `allowed_tools: ['*']`。
- 在工具选择浮窗中增加工具名称/描述搜索、全选/取消全选、单工具勾选和已选数量展示。
- 保持 `['*']`、具体原始工具名列表和空列表的现有语义；前端不提交 namespace 前缀或完整工具定义。
- 复用现有 MCP service、类型、Radix Dialog 和 Agent 编辑器 dirty/save 流程；增加工具发现状态、错误状态和必要的工具结果缓存。
- 补充 MCP 选择器核心交互测试、可访问性语义和响应式布局行为测试。

## Capabilities

### New Capabilities

无。该变更优化已有 Agent 编辑器能力，不新增后端能力边界。

### Modified Capabilities

- `agent-tool-binding`: 修改 Agent 编辑器的 MCP 搜索、绑定、实时工具选择及 `allowed_tools` 编辑交互要求。

## Impact

- 前端 `frontend/apps/web/src/features/agents/components/AgentMcpPicker.tsx` 及相关 Agent 编辑器测试。
- 复用 `frontend/apps/web/src/features/mcps/services.ts`、`types.ts` 和 `components/ui/dialog.tsx`，必要时仅补充查询参数类型或测试 mock。
- 不修改数据库、后端 API 路由、MCP 运行时或 Agent 持久化数据结构。
- 前端需要运行类型检查、相关 Vitest 测试和生产构建；变更不影响后端导入检查。
