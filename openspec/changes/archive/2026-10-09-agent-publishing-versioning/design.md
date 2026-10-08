## Context

当前 `agents` 模块只保存可编辑的 `boagent_agents` 记录，并由 `AgentSpecStorage` 生成 `draft/spec.json`。执行模块已经区分 debug 和 stream 的 spec 路径，但没有发布记录、版本指针或发布文件的可靠生成流程。现有 Agent 状态包含 `draft`、`published`、`archived`，但正常运行资格应由 `enabled` 和 `published_version` 决定，而不是由状态字段决定。

本变更只实现路线 A：固化 Agent 自身配置、模型引用、Prompt 和 Agent 参数。工具、MCP、Skill 的发布快照解析不在范围内。数据库仍由共享 UnitOfWork/AsyncSession 管理，仓储不自行提交事务；spec 文件写入必须沿用现有安全的原子替换方式。

## Goals / Non-Goals

**Goals:**

- 为每个 Agent 保存不可变的发布版本记录，并在 Agent 上指向最新成功物化的版本记录 ID。
- 将草稿配置固化为轻量 snapshot，发布时通过引用 ID 查询模型配置并生成与 draft spec 相同结构的 `published/spec.json`。
- 保证发布记录先创建，只有 published spec 创建成功后才切换 `published_version`。
- 让 debug 始终运行草稿 spec 且不受 enabled 影响；让 stream 始终运行 published spec，并要求 enabled 且存在已发布版本。
- 支持查看发布版本和将历史 snapshot 恢复为草稿，不直接改变线上版本。
- 通过数据库迁移、模块 API/表文档、后端和前端测试覆盖发布闭环。

**Non-Goals:**

- 不实现工具、MCP、Skill、Memory 的发布快照或运行时解析。
- 不保存模型凭证、完整模型配置或运行时对象到 snapshot。
- 不实现直接切换线上历史版本的 rollback；回滚只恢复草稿，重新发布才产生新的线上版本。
- 不引入任务队列、对象存储或新的外部依赖。

## Decisions

### 发布记录与草稿记录分离

新增 `boagent_agent_published`，主键 `version_id`，并保存 `agent_id`、Agent 内递增的整数 `version`、JSON `snapshot`、`published_by` 和 `published_at`。记录创建后不可更新或删除。`boagent_agents.published_version` 保存最新成功发布记录的 `version_id`，而不是整数版本号。

### Snapshot 是可生成 spec 的最小业务快照

snapshot 保存草稿中的 Agent 名称、描述、agent_type、model_id、model_config、agent_config 和 prompt 等路线 A 配置；资源 ID 列表可以保留为草稿引用，但本变更不把工具/MCP/Skill 转换为运行时配置。生成 spec 时通过 model_id 查询模型表，API key 仍沿用现有模型配置转换行为，不复制到 snapshot。

### 发布物化顺序

应用服务在事务边界内创建发布记录并获取其 `version_id`，随后以该记录的 snapshot 生成临时 published spec 并原子替换 `published/spec.json`。文件成功后才更新 `boagent_agents.published_version` 和编辑态 status。若文件失败，保留发布记录但不切换指针，旧 published spec 继续可运行；服务需返回明确发布失败，后续可重新物化该记录。

### 执行资格

debug 路由只做所有权/可见性校验并读取 draft spec，不检查 enabled 或 published_version。stream 路由读取 Agent 的 enabled 和 published_version：enabled 非真或指针为空时拒绝；通过后固定读取 `published/spec.json`，不接受 draft 版本选择参数，也不检查 status 是否为 published。编辑已发布 Agent 只将 status 重置为 draft，保留旧 published 指针和文件。

### 草稿回滚

`POST /api/v1/agents/{agent_id}/rollback` 请求体只接收同一 Agent 的 `version_id`。服务将对应 snapshot 恢复到 `boagent_agents` 草稿字段并生成 draft spec，保持 `published_version` 和 published spec 不变，status 变为 draft。引用已失效时允许先恢复草稿，但再次发布必须通过当前发布校验。

### API 与前端

提供 publish、版本列表、版本详情和 rollback API。编辑器提供发布动作、当前线上版本状态、历史版本查看和回滚到草稿反馈；前端不直接处理凭证，也不把工具/MCP/Skill 宣称为本路线已发布能力。

## Risks / Trade-offs

- [文件与数据库不是同一事务] → 先写发布记录、后写文件，只有文件成功才更新 `published_version`；启动/运维阶段可根据未指向的发布记录补偿物化。
- [模型表变化会影响重建 spec] → snapshot 只按需求保存模型 ID；发布时立即生成并固定 published 文件，后续重建应明确作为重新物化操作，未来如需完全复现再扩展模型解析快照。
- [并发发布可能计算相同 version] → 在数据库增加 `(agent_id, version)` 唯一约束，并在服务层按当前最大版本加一；冲突时回滚事务并返回可重试错误。
- [历史 snapshot 引用已删除模型] → 回滚允许恢复草稿但不绕过发布校验；再次发布时重新检查模型存在且可用。
- [现有 stream 支持 version=draft] → 修改请求 schema/路由，忽略或拒绝 draft 选择，确保正常执行永远使用 published spec。

## Migration Plan

1. 添加 `published_version` 可空字段和 `boagent_agent_published` 表、索引及 `(agent_id, version)` 唯一约束。
2. 部署后端模型、仓储、服务和 API；已有 Agent 保持草稿状态且无发布指针，不影响 debug。
3. 前端部署发布、版本和回滚交互；只有成功发布过的 Agent 可进行 stream。
4. 回滚代码时先停止新 API 流量，再回滚应用；新增表和字段可保留，旧代码忽略它们。不要删除历史发布数据，除非执行明确的反向迁移。

## Open Questions

- 第一版是否将归档 Agent 的 debug 行为限制为不可调试；本设计保留现有可见性规则，是否允许需在实现前确认。
- 发布文件失败后的“重新物化未指向版本”是否在本变更内提供管理 API，还是仅保留服务层能力。
