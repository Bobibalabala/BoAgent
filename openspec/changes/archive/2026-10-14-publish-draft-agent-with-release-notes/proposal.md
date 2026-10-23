## Why

当前 Agent 编辑页的“发布新版本”按钮无论 Agent 处于何种状态都可以直接触发发布，且发布接口没有记录本次发布的变更说明。用户可能重复发布没有草稿变更的 Agent，也无法从版本历史快速了解每个版本为何产生。需要让发布动作与 `draft` 编辑态一致，并为每个不可变发布版本保留可检索的发布备注。

## What Changes

- 仅允许当前状态为 `draft` 的 Agent 发起发布；前端禁用非草稿状态的发布入口，后端同步拒绝绕过前端的非法发布请求。
- 将发布操作改为确认式交互，允许用户填写本次发布备注；备注可选，填写时最多 500 个字符。
- 在发布请求、应用服务、发布记录表和版本响应中传递并持久化发布备注。
- 在版本历史列表和版本详情响应中展示对应发布备注，且历史版本备注随不可变记录保留。
- 更新 Agent 发布相关 API/表结构文档和前后端测试。

## Capabilities

### New Capabilities

<!-- None: this change extends the existing Agent publishing/versioning capability. -->

### Modified Capabilities

- `agent-publishing-versioning`: 增加 draft-only 发布约束、发布备注字段及其请求、持久化、响应和历史展示要求。

## Impact

- 前端 Agent 编辑页的版本发布组件、发布服务类型和组件测试。
- 后端 Agent 发布路由、请求/响应 schema、应用服务、发布 ORM/数据库初始化或迁移及相关测试。
- `docs/modules/agents/api.md` 与 `docs/modules/agents/tables.md`。
- 现有发布 API 请求体从空对象扩展为可选备注字段；响应和版本列表新增备注字段，属于向后兼容的响应扩展。
