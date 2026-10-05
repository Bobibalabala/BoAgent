## Why

Agent 当前只有草稿、发布预留和归档状态，缺少独立的运行开关。管理者无法在保留 Agent 配置和编辑权限的同时临时停止其使用；同时将启用状态混入生命周期状态会使编辑、归档和运行语义难以区分。

## What Changes

- 为 Agent 增加独立的 `enabled` 启用状态，和 `status` 生命周期状态并存。
- 新增 Agent 启用、禁用 API，并沿用 Agent 所有权权限规则。
- Agent 管理列表和卡片视图展示启用开关，支持切换并处理失败反馈。
- 新建 Agent 默认启用；复制 Agent 继承配置但创建为启用的草稿。
- 软删除 Agent 时自动禁用；禁用不影响查看、编辑、复制和归档。
- 同步数据库迁移、Agent API/表结构文档及后端和前端测试。

## Capabilities

### New Capabilities
- `agent-enable-toggle`: 管理 Agent 的启用、禁用状态及其 API 和持久化行为。

### Modified Capabilities
- `agent-management`: Agent 响应、创建/复制/删除行为和管理操作增加独立启用状态。
- `agent-management-ui`: Agent 列表增加启用状态展示和切换交互。

## Impact

- 后端 `agents` 模块的 ORM、迁移、仓储/应用服务、路由、Schema 和测试。
- 前端 Agent 类型、服务、列表组件及其测试；复用现有模型管理的 `Switch` 控件。
- `docs/modules/agents/api.md`、`docs/modules/agents/tables.md` 以及对应 OpenSpec 能力规格。
- 后续执行模块需要读取 `enabled` 来阻止禁用 Agent 启动；本次先建立可用的持久化和管理 API，不改变尚未存在的执行流程。
