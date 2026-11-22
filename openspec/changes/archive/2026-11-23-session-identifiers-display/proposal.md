## Why

会话列表当前只能通过标题、Agent 和时间定位记录，缺少稳定的 `session_id` 展示；打开会话后，每轮内容也只显示轮次序号，排查日志、关联接口请求和定位具体 Turn 时不够直接。现有 API 已返回 `session_id` 与 `turn_id`，因此现在补齐前端展示即可提升会话管理的可追踪性。

## What Changes

- 在会话管理列表增加 `session_id` 列，并支持长标识截断显示以保持表格可读性。
- 在会话详情的每一轮对话标题中显示对应的 `turn_id`。
- 为上述展示行为补充前端组件测试，验证列表和详情均使用 API 返回的稳定标识。

## Capabilities

### New Capabilities

- 无

### Modified Capabilities

- `published-agent-sessions`: 会话管理界面必须向用户展示 Session 和每轮 Turn 的稳定标识。

## Impact

- 影响 `frontend/apps/web/src/features/sessions/SessionsPage.tsx` 及其测试文件。
- 不修改后端路由、响应结构、数据库表或 API 类型；继续使用现有 `session_id` 和 `turn_id` 字段。
- 不引入新的依赖或迁移步骤。
