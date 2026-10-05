# agents 表结构

| 表名 | 用途 |
|------|------|
| `boagent_agents` | 保存用户 Agent 的可编辑态配置 |

## `boagent_agents`

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `agent_id` | VARCHAR(32) | PK, NOT NULL | `{agent}` 前缀的 Agent ID |
| `owner_id` | VARCHAR(32) | NOT NULL, INDEX | 所属用户 ID |
| `name` | VARCHAR(100) | NOT NULL | Agent 名称 |
| `description` | VARCHAR(500) | NULL | Agent 描述 |
| `status` | VARCHAR(20) | NOT NULL | `draft`、`published`、`archived`；创建默认为 `draft` |
| `enabled` | SMALLINT | NOT NULL | 启用开关，`1` 表示启用、`0` 表示禁用；创建和迁移默认为 `1` |
| `agent_type` | VARCHAR(20) | NOT NULL | Agent 行为类型：`react` 或 `planning`；默认 `react` |
| `model_id` | VARCHAR(32) | NULL | 模型目录 ID；草稿阶段允许为空 |
| `model_config` | JSON | NOT NULL | 模型参数对象，如 `temperature`、`top_k` |
| `agent_config` | JSON | NOT NULL | Agent 参数对象，如 `max_iterations` |
| `prompt` | JSON | NOT NULL | Prompt 对象，包含 `system` 与 `developer` |
| `tool_ids` | JSON | NOT NULL | 工具 ID 字符串列表 |
| `mcp_ids` | JSON | NOT NULL | MCP ID 字符串列表 |
| `skill_ids` | JSON | NOT NULL | Skill ID 字符串列表 |
| `created_at` | BIGINT | NOT NULL | UTC 毫秒时间戳 |
| `updated_at` | BIGINT | NOT NULL | UTC 毫秒时间戳 |
| `deleted_at` | BIGINT | NULL | 软删除时间；非空表示已删除 |

索引：

- `idx_boagent_agents_owner_visible`：`owner_id, deleted_at, status`
- `idx_boagent_agents_name`：`name, agent_id`

## 状态语义

- `draft`：可编辑草稿，创建和任何编辑后的状态。
- `published`：为后续发布态预留，本次不提供发布接口。
- `archived`：已归档，默认 Agent 列表不展示。

`enabled` 与 `status` 独立：禁用只表示暂不可用，不改变草稿、发布或归档生命周期；禁用 Agent 仍可查看和编辑。软删除时自动设置为禁用。

删除只设置 `deleted_at`，不物理删除。Agent 的发布快照、执行记录和会话属于后续能力，不在本表中创建。
