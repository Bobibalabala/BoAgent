- 原始文件仅存于私有 S3/MinIO；正式 object key 为 `sessions/{session_id}/attachments/{file_id}`，Debug object key 为 `debug-sessions/{session_id}/attachments/{file_id}`。
- 正式会话每轮的附件元数据保存在 `boagent_turns.attachments` JSON 列；Debug turn 附件快照和统一消息格式存于 Redis。
- 正式与 Debug 会话使用统一 Redis session/turn/message JSON 结构，Debug TTL 为 24 小时；正式 turn 先暂存 Redis，再由请求 UoW 固化到 SQL。Redis 保存 `persistence_status`，SQL commit 失败时写应用 error 日志，Redis 暂存消息保留。
- 应用不为任何 S3 附件设置到期时间，也不运行自动删除任务。正式 Session 软删除和 Debug reset/TTL 只影响数据库/Redis 会话状态，不删除 S3 对象；对象通过独立的运维策略管理。

`query.blocks` 与 Redis user message 保存有序用户文本和附件 ID，不保存文件本体或提取的全文。会话详情把正式 `attachments` 字段投影为安全展示 metadata，绝不返回 object key。
