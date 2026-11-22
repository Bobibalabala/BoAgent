## 1. 后端 SSE reasoning 转发

- [x] 1.1 在正式与 Debug 共用的 SSE 路由中拆分 reasoning 与普通回答的发送条件，确保允许展示的 reasoning-only `message.delta` 不被丢弃。
- [x] 1.2 保持 Skill 协议消息过滤、assistant 文本聚合、tool call 处理和 answer 持久化逻辑不变，确认 reasoning 不进入正式 answer 或后续上下文。
- [x] 1.3 增加后端测试：reasoning-only 增量、reasoning 与文本交错、无 reasoning、未允许 reasoning 不出现在公共 SSE。

## 2. 前端消息聚合与共享展示

- [x] 2.1 抽取或调整共享的 reasoning 展示组件，统一 Debug 和正式对话的默认展开、流式可见、手动折叠及 Markdown 安全渲染行为。
- [x] 2.2 保持 `applyDebugEvent` 对 reasoning-only、同一 message ID 多个增量、assistant 前插入和 tool call 交错的聚合规则，并补充必要的类型收窄。
- [x] 2.3 修改正式 `ChatPage` 渲染 reasoning，不再静默丢弃，并确保空 reasoning 不生成 UI。
- [x] 2.4 调整 DebugPanel 使用共享 reasoning 展示行为，保持现有调试布局、自动滚动、工具卡片和等待状态不变。

## 3. 前端测试

- [x] 3.1 增加或更新正式对话页面测试：reasoning 默认展开、输出过程中可手动折叠、回答位于 reasoning 之后、普通回答无空 reasoning。
- [x] 3.2 增加或更新 DebugPanel 测试：默认展开、可访问属性、输出过程中可手动折叠、reasoning 与 assistant/tool 消息顺序一致。
- [x] 3.3 增加正式 session hook 或共享聚合测试，验证正式 SSE reasoning-only 事件能够进入消息状态且不会写入历史恢复结果。
- [x] 3.4 增加正式对话滚动测试，验证 thinking 增量在底部自动跟随、用户上滑后暂停、回到底部后恢复。
## 4. 验证与文档

- [x] 4.1 运行前端相关 Vitest 测试和 TypeScript 检查，修复新增行为导致的问题。
- [x] 4.2 运行后端 SSE 与消息转换相关测试，并执行项目要求的后端导入检查。
- [x] 4.3 根据实现结果同步正式对话、Debug 展示和 reasoning 不持久化相关文档或 OpenSpec 产物，确认任务与实现一致。
