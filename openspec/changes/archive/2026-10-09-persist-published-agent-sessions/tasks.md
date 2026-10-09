## 1. 模块与数据基础

- [x] 1.1 创建 `sessions` 模块目录、应用/表现/基础设施层，并按模块约定建立 public capability
- [x] 1.2 创建 `docs/modules/sessions/tables.md`，记录 `boagent_sessions` 与 `boagent_turns` 表字段、索引、唯一约束和状态
- [x] 1.3 创建 `docs/modules/sessions/api.md`，记录 Session 列表、详情、删除和 published turn 关联 API
- [x] 1.4 实现 Session/Turn ORM、异步 Repository、应用服务和 Alembic migration
- [x] 1.5 增加 owner、Agent 归属、软删除、`(session_id, turn_index)` 唯一约束及 running Turn 查询索引
- [x] 1.6 在 Agent 配置文档与发布快照中增加 `agent_config.context.history_turns`，定义默认值 10、平台硬上限 50、非负整数校验及 published 固化行为

## 2. Session 与 Turn 用例

- [x] 2.1 实现 published 首轮创建 Session、分配 Turn ID/turn_index 并保存结构化 query
- [x] 2.2 实现已拥有 Session 的归属校验、Agent 匹配校验、已删除 Session 拒绝和 Session 列表/详情/删除用例
- [x] 2.3 实现同一 Session 单 running Turn 约束与 `session_busy` 错误
- [x] 2.4 实现 supplied `turn_id` 的幂等检查，避免重复执行已完成 Turn
- [x] 2.5 实现 Turn 完成、失败、取消的短事务更新，保存 answer、tool_calls、usage、错误和时间字段
- [x] 2.6 实现历史 Turn 有界查询，按 turn_index 排序且只为上下文返回 completed Turn

## 3. Execution 与 SSE

- [x] 3.1 将 published execution 的事件标识从 `run_id/seq` 调整为 `turn_id/event_seq`，移除 SSE envelope 的 schema_version 和 run_id
- [x] 3.2 让 published 请求创建/更新持久化 Turn，debug 路径保持完全不落库
- [x] 3.3 扩展 ContextManager，从 published spec 的 `agent_config.context.history_turns` 读取历史轮数策略，将有界 completed query/answer 历史转换为 runtime 消息并保留当前 query 在末尾
- [x] 3.4 在 SSE 流中聚合 assistant blocks、tool call 名称/参数/结果/状态/耗时和 usage，输出完整 `message.completed`
- [x] 3.5 统一 published 终态事件为 `turn.started`、`turn.completed`、`turn.failed`、`turn.cancelled`，并映射稳定错误码和脱敏消息
- [x] 3.6 实现用户取消与客户端断开对 Agent runtime 的取消传播，保存部分 answer 后标记 cancelled
- [x] 3.7 保持 token 级事件不落库，验证 runtime 资源和短事务在成功/失败/取消路径正确释放

## 4. Published H5 前端

- [x] 4.1 增加 Session 列表/详情 API 客户端，并在 published 页面进入时加载服务端历史
- [x] 4.2 更新 published stream 请求和事件类型，保存服务端 session_id/turn_id，不在客户端生成 Session ID
- [x] 4.3 将文本输入编码为 query.blocks，将流式结果聚合为 answer.blocks/tool_calls，并兼容缺失可选字段
- [x] 4.4 渲染持久化 query/answer，按 turn_index 恢复历史并显示 cancelled/failed 状态
- [x] 4.5 增加工具调用展示：工具名称、参数、执行结果、状态和耗时；无工具调用时不显示空详情
- [x] 4.6 在 Session 有 running Turn 时禁用发送，处理 `session_busy`、取消和 SSE 断开状态

## 5. 测试与文档验证

- [x] 5.1 编写 sessions Repository/Service 测试，覆盖 owner 隔离、Agent 匹配、唯一顺序、软删除和幂等
- [x] 5.2 编写 execution/SSE 测试，覆盖 published 持久化、debug 无副作用、完成/失败/取消、部分 answer 和事件 envelope
- [x] 5.3 编写历史上下文和 Agent `history_turns` 配置测试，覆盖默认值 10、上限 50、0 轮、结构化 query/answer/tool_calls、文本/文件/图片 block 形状和有界历史
- [x] 5.4 编写前端历史恢复、发送锁定、工具详情、错误/取消渲染测试
- [x] 5.5 运行后端导入检查与非集成测试，运行前端类型检查和测试，并同步模块文档
