# execution Redis debug state

Debug session、turn history、附件快照只保存在 Redis JSON key 中，不创建 SQL 表。

| Key | 内容 | TTL |
|-----|------|-----|
| `agent:debug:session:{session_id}` | owner、Agent、创建/更新时间、turns 数组（有序 query blocks、attachments 元数据、answer、status） | 1 天；活动时刷新 |
| `agent:debug:turn:{turn_id}` | turn 到 debug session ID 的反查索引 | 与 session 一致 |
| `attachments:metadata:{file_id}` | pending upload metadata 与 S3 object key | pending metadata 24 小时；Debug session 活动刷新 session key，但不延长或删除 S3 对象 |

Redis 值必须使用 JSON，不使用 pickle。Debug session reset/TTL 只删除 Redis debug state。正式对象使用 `sessions/{session_id}/attachments/{file_id}`，Debug 对象使用 `debug-sessions/{session_id}/attachments/{file_id}`。应用不创建 S3 expiry index、不运行自动删除任务；正式 Session 软删除和 Debug reset/TTL 均不删除 S3 对象。
