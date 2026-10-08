## Why

Agent 当前只有可编辑记录和草稿运行时 spec，没有不可变的发布版本，导致线上运行配置无法与草稿隔离，也无法查看或回滚历史配置。本变更建立路线 A 的发布版本闭环，让 Agent 在发布后固化配置，同时允许继续编辑草稿而不影响当前线上版本。

## What Changes

- 新增 `boagent_agent_published` 不可变发布版本表，保存 Agent 内递增的 `version`、发布者、发布时间和可重新生成运行时 spec 的 `snapshot`。
- 为 `boagent_agents` 增加 `published_version`，指向最新成功物化的发布记录 `version_id`。
- 新增发布、发布版本列表/详情和回滚到草稿的 Agent API。
- 发布时先持久化发布记录，再根据该记录的 snapshot 生成与草稿 spec 结构一致的 `published/spec.json`，文件成功后才更新 `published_version`。
- 路线 A 的 snapshot 只固化 Agent 配置和模型引用；生成 spec 时通过 `model_id` 查询模型配置，不在 snapshot 中保存凭证或工具/MCP/Skill 运行配置。
- Debug 固定使用 `draft/spec.json`，不受 `enabled` 或 `published_version` 影响。
- Stream 固定使用 `published/spec.json`，仅要求 `enabled = 1` 且 `published_version` 非空，不要求 `status = published`。
- 回滚 API 将指定历史发布版本的 snapshot 恢复为草稿并重新生成 draft spec，不切换当前线上版本；之后再次发布产生新的版本号。
- 更新后端迁移、模块文档、前端 Agent 编辑器/版本交互和测试。

## Capabilities

### New Capabilities
- `agent-publishing-versioning`: Agent 发布版本持久化、发布物化、版本查询和回滚草稿。

### Modified Capabilities
- `agent-management`: Agent 编辑态增加最新发布记录引用，并提供发布/版本/回滚管理 API。
- `agent-runtime-spec`: 增加 published spec 的生成、版本快照转换和 draft/published 文件职责。
- `agent-turn-api`: 明确 debug 使用 draft 且不检查 enabled，stream 只使用 published spec 并检查 enabled/published_version。
- `agent-enable-toggle`: enabled 成为 stream 正常运行资格条件，但不影响 debug。

## Impact

- 后端 `agents` 模块 ORM、仓储、应用服务、路由和 schema；`execution` 模块的 turn 路由与 spec 路径使用方式。
- Alembic 新迁移和 `docs/modules/agents/` 的表/API 文档。
- `AgentSpecStorage`/相关 spec 转换逻辑，以及 `boagent_agents` 的数据库字段。
- 前端 Agent 编辑器和列表需要展示发布版本状态、触发发布、查看版本并回滚到草稿。
- 新增后端单元/API/集成测试和前端交互测试；不引入工具、MCP、Skill 模块或新的外部依赖。
