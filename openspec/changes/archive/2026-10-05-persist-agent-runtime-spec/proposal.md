## Why

Agent 的数据库记录目前没有对应的运行时文件快照，运行时无法从稳定的文件路径直接加载 Agent 配置。为让可运行 Agent 的配置能够脱离管理接口被加载，需要在草稿保存后将运行时配置固化到 `AI_DIR` 下，并在 Agent 不可用时移除该文件。

## What Changes

- 增加 Agent 运行时 spec 文件持久化能力，文件路径为 `AI_DIR/agents/{agent_id}/draft/spec.json`。
- 增加 `AI_DIR` 进程配置，默认值为 `.data`；相对路径相对于进程当前工作目录解析。
- 创建、修改、复制 Agent 时生成或覆盖运行时 `spec.json`。
- 服务启动时为所有未软删除的 Agent（包括禁用和归档 Agent）生成或覆盖 `spec.json`。
- 服务停止时删除所有 Agent 的 draft spec 文件。
- 禁用和重新启用 Agent 不再决定 draft spec 文件的删除或重建。
- 软删除 Agent 时删除对应的 `spec.json`。
- 使 `spec.json` 仅包含运行时加载需要的 Agent 配置，不包含 `spec_version`、所有者信息、管理状态、启用状态、删除时间和数据库时间戳。
- 为文件写入、覆盖、删除和 Agent 生命周期集成增加测试与相关文档。

## Capabilities

### New Capabilities

- `agent-runtime-spec`: 管理 Agent 运行时 spec 文件的格式、路径、写入和删除生命周期。

### Modified Capabilities

- `agent-management`: Agent 创建、修改、复制、启用、禁用和删除行为增加运行时 spec 文件同步要求。

## Impact

- 后端 Agent 模块的应用服务和基础设施层。
- 核心进程配置 `Settings` 及 `.env` 配置说明。
- Agent 模块测试、运行时加载约定和模块 API 文档。
- 本变更不新增数据库表，不改变 HTTP 请求和响应字段；文件系统成为 Agent 配置的派生运行时存储。
