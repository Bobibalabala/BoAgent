## Context

Agent 管理已经使用 `status` 表示编辑生命周期（`draft`、`published`、`archived`），而模型目录已经使用独立的 `enabled` 字段和 enable/disable 动作。Agent 当前没有可单独控制运行可用性的字段，前端列表也没有开关。该变更横跨数据库迁移、后端 agents 模块、Agent 管理 UI 和模块文档。

## Goals / Non-Goals

**Goals:**

- 使用独立的布尔语义 `enabled` 表示 Agent 是否可用，不改变 `status` 的生命周期含义。
- 为已认证用户提供遵循 Agent 所有权规则的启用、禁用 API。
- 在 Agent 列表的卡片和表格视图提供可访问的 Switch，并在请求失败时恢复展示状态。
- 让现有记录安全迁移为启用状态，保持现有管理功能兼容。
- 覆盖创建、复制、删除、切换和权限边界的后端测试，以及服务和 UI 的前端测试。

**Non-Goals:**

- 不实现 Agent 发布、恢复归档或执行接口。
- 不把 `enabled` 加入普通配置 PATCH 请求；切换必须使用资源动作接口。
- 不在本次变更中新增执行模块逻辑；未来执行入口必须另行读取该字段。
- 不改变归档筛选、软删除可见性或 Agent 配置字段语义。

## Decisions

### 1. 新增独立 `enabled` 列

在 `boagent_agents` 增加非空 `SmallInteger` 列，ORM 对外按 `bool` 使用，默认值为 `1`。迁移已有记录时统一设置为启用。这样可以独立表达“草稿但启用”和“已归档但禁用”，避免扩展 `status` 枚举导致生命周期与可用性耦合。

备选方案：将 `status` 扩展为 `disabled`。不采用，因为它会把编辑态、发布态、归档态和运行开关混为一个互斥状态，无法表达两个维度的组合。

### 2. 使用资源动作 API

新增：

- `POST /api/v1/agents/{agent_id}/enable`
- `POST /api/v1/agents/{agent_id}/disable`

服务层新增 `aset_enabled(agent_id, enabled, actor_id, is_admin)`，先复用现有 `aget` 做所有权校验，再更新 `enabled` 和 `updated_at`。路由返回完整 Agent 响应。普通用户只能切换自己的 Agent，管理员可切换任意未删除 Agent。

备选方案：允许 PATCH `{ "enabled": false }`。不采用，因为启用/禁用是明确的有副作用动作，且现有模型管理已经建立了动作接口模式。

### 3. 明确默认和派生行为

- 创建 Agent：`enabled = true`。
- 复制 Agent：新记录为 `draft` 且 `enabled = true`，不复制来源的禁用状态，避免复制出一个无法直接使用的副本。
- 软删除：设置 `enabled = false`，同时设置 `deleted_at`。
- 更新配置、归档：不隐式修改 `enabled`。
- 禁用：仍可查看、编辑、复制和归档；列表继续展示，并使用开关反映状态。

### 4. 前端以服务器响应为准

`agentService` 增加 `setEnabled(agentId, enabled, token)`，按目标状态调用 enable/disable endpoint。列表组件在切换时先显示提交状态，成功后调用现有刷新回调；失败时刷新或恢复原值并显示错误。使用现有 `Switch` 组件，不把启用状态并入 `AgentStatusBadge`，因为两者语义不同。

### 5. 文档和规格同步

更新 `docs/modules/agents/api.md` 和 `docs/modules/agents/tables.md`，并在本变更的 capability delta specs 中完整修改受影响的 Agent 管理和 UI 要求；新增 `agent-enable-toggle` 规格描述独立开关、权限、默认值和错误行为。

## Risks / Trade-offs

- [历史数据默认启用可能让未来执行入口立即看到所有旧 Agent] → 本次执行入口尚未实现；迁移记录默认启用以保持向后兼容，未来运行入口必须显式过滤 `enabled = true`。
- [数据库使用 SmallInteger 而不是原生 Boolean] → 与现有模型目录实现保持一致，并在 API Schema 和 ORM 边界统一转换为布尔语义。
- [网络请求失败造成开关短暂跳变] → 禁用重复操作，失败后恢复本地值并显示错误；成功后以刷新后的服务端数据为准。
- [归档且启用的组合状态可能令人困惑] → 本次不提供恢复归档；UI 同时显示生命周期徽章和启用开关，文档明确两者独立。
- [迁移回滚会丢失新列数据] → downgrade 仅移除列；回滚前应停止使用新 API，重新部署旧版本不会读取该列。

## Migration Plan

1. 部署包含新增列和默认值的 Alembic migration，将已有 Agent 设置为 `enabled = 1`。
2. 部署后端 ORM、服务、路由、Schema 和测试变更。
3. 部署前端服务和列表开关；旧前端可继续读取新增响应字段而不影响已有操作。
4. 验证普通用户/管理员权限、启用/禁用持久化和软删除行为。
5. 如需回滚，先回滚前端和后端，再执行 downgrade 移除 `enabled` 列；保留旧 API 行为。

## Open Questions

- 未来执行模块是否需要在运行开始时再次检查 `enabled`，以及运行中禁用是否影响已启动任务，不在本变更中决定。
