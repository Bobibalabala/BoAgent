## 1. MCP 列表与绑定交互

- [x] 1.1 重构 `AgentMcpPicker` 的本地状态，增加 MCP 搜索关键字、加载/错误/空状态和按 MCP ID 管理的选择器状态
- [x] 1.2 为 MCP 列表增加可访问搜索框、名称/namespace/描述过滤、独立滚动布局和稳定的无结果提示
- [x] 1.3 将 MCP 卡片改为独立 checkbox 与工具配置触发操作，正确处理绑定、解除绑定、禁用 MCP 和 dirty 状态

## 2. 工具选择浮窗

- [x] 2.1 使用现有 Radix Dialog 组件实现当前 MCP 工具配置浮窗，补齐标题、描述、关闭、取消和完成交互及响应式限高布局
- [x] 2.2 接入 MCP 工具实时发现、按 MCP ID 缓存、重新发现和过期响应保护，覆盖加载、失败、重试、空目录状态
- [x] 2.3 增加工具名称/描述搜索、工具列表独立滚动和无匹配状态，确保搜索只过滤展示内容
- [x] 2.4 实现全选、取消全选、wildcard 下取消单项、具体工具勾选及选择统计，保持 `allowed_tools` 语义不变

## 3. 可访问性与测试

- [x] 3.1 为 MCP 搜索、MCP checkbox、工具 checkbox、Dialog 状态和操作按钮补齐 label、aria 属性、focus-visible 状态与键盘操作
- [x] 3.2 更新或新增 `AgentMcpPicker` 测试，覆盖 MCP 搜索、默认 wildcard、部分选择、空选择、工具搜索和关闭后状态保留
- [x] 3.3 增加异步 discovery 失败、重试、缓存和 stale response 测试，并验证不提交 namespace-prefixed 工具名
- [x] 3.4 运行前端相关 Vitest 测试、TypeScript 检查和生产构建，修复发现的问题并记录验证结果
