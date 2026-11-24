# agents 表结构

| 表名 | 用途 |
|------|------|
| `boagent_agents` | 保存用户 Agent 的可编辑态配置和当前线上版本指针 |
| `boagent_agent_published` | 保存不可变的 Agent 发布配置快照 |

## `boagent_agents`

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `agent_id` | VARCHAR(32) | PK, NOT NULL | `{agent}` 前缀的 Agent ID |
| `owner_id` | VARCHAR(32) | NOT NULL, INDEX | 所属用户 ID |
| `name` | VARCHAR(100) | NOT NULL | Agent 名称 |
| `description` | VARCHAR(500) | NULL | Agent 描述 |
| `status` | VARCHAR(20) | NOT NULL | `draft`、`published`、`archived`；编辑或回滚后为 `draft` |
| `enabled` | SMALLINT | NOT NULL | 启用开关，`1` 表示允许 stream，`0` 表示禁止 stream |
| `workspace_enabled` | SMALLINT | NOT NULL | Session workspace 能力开关，`1` 表示发布执行暴露文件工具；旧记录缺失时按启用处理 |
| `published_version` | VARCHAR(32) | NULL | 最新成功生成 published spec 的发布记录 `version_id` |
| `agent_type` | VARCHAR(20) | NOT NULL | `react` 或 `planning` |
| `model_config` | JSON | NOT NULL | 唯一模型配置字段；必须包含 `models.chat`，可选包含 `models.image_generation`，每个角色保存模型目录 ID 与角色参数 |
| `agent_config` | JSON | NOT NULL | Agent 参数对象 |
| `prompt` | JSON | NOT NULL | Prompt 对象 |
| `tool_ids` | JSON | NOT NULL | 编辑态工具 ID 列表；工具运行配置不冗余存入 Agent 记录，保存时按 ID 生成 draft spec 工具快照 |
| `mcp_bindings` | JSON | NOT NULL | 编辑态 MCP 绑定数组，每项为 `mcp_id` + `allowed_tools`；具体名称为 MCP 原始工具名，`["*"]` 表示全部，空数组表示不暴露。保存时由服务端按绑定读取 `boagent_mcps` 生成 draft spec 的自包含完整 MCP 连接快照（含 transport、连接字段、`tool_namespace`、加密直接凭据、timeout） |
| `skill_ids` | JSON | NOT NULL | 编辑态 Skill ID 列表；发布/执行 spec 同步保存 `name`、`description` 和 `/skills/<skill_id>/SKILL.md` 入口，运行时解析为本地物化 Skill 的只读目录 |
| `created_at` | BIGINT | NOT NULL | UTC 毫秒时间戳 |
| `updated_at` | BIGINT | NOT NULL | UTC 毫秒时间戳 |
| `deleted_at` | BIGINT | NULL | 软删除时间 |

## `boagent_agent_published`

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `version_id` | VARCHAR(32) | PK, NOT NULL | 发布记录 ID，存入 `boagent_agents.published_version` |
| `agent_id` | VARCHAR(32) | NOT NULL, INDEX | 所属 Agent ID |
| `version` | INTEGER | NOT NULL | Agent 内递增版本号，从 `1` 开始 |
| `snapshot` | JSON | NOT NULL | 可重新生成 published spec 的 Agent 配置快照；不包含发布备注 |
| `release_note` | VARCHAR(500) | NULL | 本次发布的可选备注；空白或历史记录为空时为 NULL，发布记录不可变 |
| `published_by` | VARCHAR(32) | NOT NULL | 发布用户 ID |
| `published_at` | BIGINT | NOT NULL | 发布时间；发布记录不可变，因此不单独设置 `created_at` |

`(agent_id, version)` 唯一。发布记录创建后不更新、不删除。snapshot 保存 Agent 配置、资源 ID 和不可变工具运行时快照，不保存发布备注、模型凭证或解析后的模型密钥。新版 snapshot 在 `model_config.models` 中冻结 chat 与可选 image_generation 角色的模型 ID 和安全参数；生成 published spec 时通过角色 ID 查询模型记录。

只有 `status = draft` 的 Agent 可以创建新的发布记录；`published` 或 `archived` 状态的发布请求会被拒绝。备注不参与运行时 spec 生成。

`boagent_agents.model_id` 已由迁移 `20261125_drop_agent_model_id` 删除。新建、更新、发布、回滚和运行时 spec 只使用 `model_config.models`；旧数据不会自动转换，部署前需由管理员手动清理旧 Agent 与发布快照。
- `status` 表示编辑态/归档态，不是 stream 资格条件。
- 编辑已发布 Agent 或回滚历史版本后，status 为 `draft`，但旧 `published_version` 和 published spec 继续有效。
- `enabled = 1` 且 `published_version` 非空时可以 stream，即使 status 为 `draft`。
- 回滚只把历史 snapshot 恢复到草稿；再次发布会创建更大的新 `version`，不会覆盖旧记录。
