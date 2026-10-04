## Why

平台已经具备模型目录和 Agent 运行时创建器，但还没有保存用户 Agent 编辑配置的业务模块。需要先建立一个稳定的编辑态配置边界，使用户可以维护名称、提示词、模型及其参数、Agent 参数和工具/MCP/Skill 引用，并为后续发布快照和执行态初始化提供明确的数据来源。

## What Changes

- 新增 `agents` 业务模块及 `boagent_agents` 编辑态配置表。
- 支持创建、详情查询、分页列表、更新、复制、归档和软删除 Agent。
- Agent 保存所属用户 `owner_id`，普通用户只能操作自己的记录，管理员可以查看和编辑所有未删除记录。
- 列表支持名称和描述模糊搜索、分页，默认按名称升序排序。
- 保存模型 ID、模型参数 JSON、Agent 参数 JSON、系统提示词，以及工具/MCP/Skill ID JSON 列表。
- 维护 `draft`、`published`、`archived` 状态；创建为 `draft`，编辑会重置为 `draft`，本次不实现发布流程。
- 复制生成当前用户拥有的草稿副本，名称追加 `-复制版`，并复制编辑态配置引用。
- 删除使用软删除，正常列表和详情不返回已删除记录。
- 数据库访问统一复用 `boagent.core.infra.database` 的 Session、UnitOfWork 和 BaseRepository；只有确认缺少通用能力时才先扩展 core 数据库层。
- 同步新增 Agent 模块的表结构、API 文档和测试规范所需实现任务。

## Capabilities

### New Capabilities

- `agent-management`: 管理用户 Agent 的编辑态配置、生命周期状态、查询和复制操作。

### Modified Capabilities

无。

## Impact

- 后端新增 `backend/boagent/modules/agents/` 模块、迁移和 `backend/tests/modules/agents/` 测试。
- 新增 Agent 管理 HTTP API，并接入现有鉴权、统一响应和请求级数据库事务。
- 新增 `docs/modules/agents/tables.md` 与 `docs/modules/agents/api.md`。
- 未来发布态和执行态将读取本模块定义并生成不可变快照；本次不创建发布快照表、不实现发布接口、不实现运行接口、不实现分享功能。
- 需要确认模型引用是否允许在草稿阶段为空；设计按“允许先创建空白草稿，发布前再校验”处理。
