# sessions 表结构

| 表名 | 用途 |
|------|------|
| `boagent_sessions` | 已发布 Agent 正式对话的会话容器 |
| `boagent_turns` | Session 内一轮 query/answer 及执行状态 |

## `boagent_sessions`

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `session_id` | VARCHAR(32) | PK | `session.xxx` |
| `owner_id` | VARCHAR(32) | NOT NULL | 用户 ID |
| `agent_id` | VARCHAR(32) | NOT NULL | 对话所属 Agent |
| `title` | VARCHAR(200) | NULL | 首条文本 query 摘要 |
| `deleted_at` | BIGINT | NULL | 软删除时间 |
| `created_at` | BIGINT | NOT NULL | UTC 毫秒时间戳 |
| `updated_at` | BIGINT | NOT NULL | UTC 毫秒时间戳 |
| `last_turn_at` | BIGINT | NULL | 最近一轮完成/变更时间 |

索引：`(owner_id, updated_at)`、`(agent_id, owner_id)`。

## `boagent_turns`

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| `turn_id` | VARCHAR(32) | PK | `turn.xxx` |
| `session_id` | VARCHAR(32) | NOT NULL | 所属 Session |
| `agent_id` | VARCHAR(32) | NOT NULL | 执行时的 Agent |
| `agent_version_id` | VARCHAR(32) | NOT NULL | 执行时的 published version |
| `turn_index` | INTEGER | NOT NULL | Session 内从 1 开始的顺序 |
| `status` | VARCHAR(20) | NOT NULL | `running` / `completed` / `failed` / `cancelled` |
| `query` | JSON | NOT NULL | 有序 `{blocks: [...]}`；不存文件内容，不另存 `input_text` |
| `attachments` | JSON | NULL | 该 turn 附件 metadata snapshots：`file_id`、filename、MIME、size、object_key、block_index |
| `answer` | JSON | NULL | `{blocks: [...], tool_calls: [...]}` |
| `usage` | JSON | NULL | 输入/输出/总 token 等使用量 |
| `error_code` | VARCHAR(64) | NULL | 稳定的 Turn 错误分类 |
| `error_message` | VARCHAR(500) | NULL | 脱敏、面向用户的错误提示 |
| `started_at` | BIGINT | NOT NULL | 开始执行时间 |
| `completed_at` | BIGINT | NULL | 终态时间 |
| `created_at` | BIGINT | NOT NULL | 创建时间 |

约束和索引：

- `UNIQUE(session_id, turn_index)` 保证 Session 内顺序唯一。
- `(session_id, turn_index)` 支持历史查询和上下文构建。
- `(session_id, status)` 支持检查是否已有 running Turn。
- `(session_id, turn_id)` 支持 Turn 幂等查询。

Session 和 Turn 的写入由应用服务组合，Repository 不调用 `commit`。debug 执行不创建上述任何记录。
