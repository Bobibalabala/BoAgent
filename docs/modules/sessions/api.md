# sessions API

前缀：`/api/v1/sessions`。所有接口需要登录，Session 只能由所属用户访问。

## 路由

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/sessions` | 当前用户的 Session 列表，可按 `agent_id`、创建时间范围筛选并分页 |
| GET | `/api/v1/sessions/{session_id}` | Session 详情及按 `turn_index` 排序的 Turn 历史 |
| DELETE | `/api/v1/sessions/{session_id}` | 软删除 owned Session；不删除 S3 附件 |
| GET | `/api/v1/sessions/{session_id}/workspace/files` | 列出 active owned Session 的 Agent workspace 文件 |
| GET | `/api/v1/sessions/{session_id}/workspace/files/content?path=<relative_path>` | 读取预览内容或下载 workspace 文件 |
| POST | `/api/v1/agents/{agent_id}/turn/stream` | 创建/继续 published Session，并以 SSE 执行一轮 |
| POST | `/api/v1/agents/{agent_id}/turn/debug` | draft 调试；不创建或更新 Session/Turn |

## Session 列表

`GET /api/v1/sessions` 支持以下 query 参数：

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `agent_id` | 无 | 按 Agent 筛选 |
| `created_from` | 无 | `created_at` 起始毫秒时间戳，包含边界 |
| `created_to` | 无 | `created_at` 截止毫秒时间戳，包含边界 |
| `page` | `1` | 从 1 开始；小于 1 时按 1 处理 |
| `page_size` | `20` | 每页条数，服务端限制为 1–100 |

默认按 `updated_at` 倒序（同一时间按 `session_id` 升序）返回，列表条目包含 `agent_name`、`turn_count`、`title`、`created_at`、`updated_at` 和 `last_turn_at`。只返回关联 Agent 仍存在且未软删除的会话。所有筛选始终叠加当前用户 owner 条件。详情接口遇到 Agent 已删除或不存在的会话时返回 `404 session not found`，不返回历史内容。`created_from > created_to` 返回 HTTP 400、业务码 `40020`。

## Session workspace 文件

以上两个 workspace 路由只允许当前登录用户访问其未软删除的正式 Session。Session owner 和 Agent ID 由数据库 Session 记录确定，客户端只提交 workspace 相对 `path`，不能指定磁盘根目录。文件列表和内容在请求时直接读取 `AI_DIR/{WORKSPACE_DIR}/{owner_id}/{agent_id}/{session_id}/`，不写入 `boagent_turns` 或创建额外数据库表；因此 Session 详情重新加载后仍可从持久卷取回文件。

列表返回 `{files: [{path, name, size, media_type, modified_at}]}`，最多 1000 项；不存在的 workspace 返回空列表，不创建目录。内容读取最多 25 MiB，拒绝绝对路径、`..`、反斜杠、符号链接、目录及根目录外路径。文本 `text/plain`/`text/markdown`/`text/csv`、PNG、JPEG、WebP 可 inline 预览，HTML、SVG 及其他 MIME 强制以 `application/octet-stream` 下载；响应设置 `X-Content-Type-Options: nosniff` 和 `Cache-Control: private, no-store`。用户上传附件仍由附件接口/Turn 快照管理，不进入 workspace 列表。Session 软删除后路由拒绝读取；本变更不清理 workspace 磁盘目录。

## Published turn 请求体

`blocks` 与 legacy `message` 二选一。`blocks` 按输入顺序保存文字和附件引用，最多 5 个 file/image block；附件只提交 `file_id`，文件内容不进入请求体或 Turn query。服务端验证附件属于当前 owner、Agent 和 Session，并从服务端 metadata 取得文件名与 MIME。

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `blocks` | object[] | 与 `message` 二选一 | 有序 text/file/image blocks |
| `message` | string | 与 `blocks` 二选一 | 兼容旧 text-only 请求 |
| `session_id` | string | 否 | 正式会话 ID |
| `turn_id` | string | 否 | 客户端追踪字段；当前不承担幂等或恢复职责 |
| `version` | `published` | 否 | 只接受 `published` |

```json
{
  "blocks": [
    {"type": "text", "text": "请总结这篇文章"},
    {"type": "file", "file_id": "file_123"},
    {"type": "image", "file_id": "file_456"}
  ],
  "session_id": "session_123",
  "turn_id": "turn_456",
  "version": "published"
}
```

当前文本请求由服务端转换为：

```json
{
  "blocks": [
    {"type": "text", "text": "请总结这篇文章"},
    {"type": "file", "file_id": "file_123", "name": "report.txt", "mime_type": "text/plain"},
    {"type": "image", "file_id": "file_456", "name": "chart.png", "mime_type": "image/png"}
  ]
}
```

请求方不能覆盖 Agent published snapshot 中的 `agent_config.context.history_turns`。

## SSE 事件

每个事件使用 `event: turn.chunk`，JSON data 字段为：

```json
{
  "event_id": "turn_456:2",
  "turn_id": "turn_456",
  "session_id": "session_123",
  "event_seq": 2,
  "kind": "message.delta",
  "data": {"content_delta": "你好"},
  "timestamp": "2026-10-09T12:00:00.000+00:00"
}
```

生命周期事件为 `turn.started`、`turn.completed`、`turn.failed`、`turn.cancelled`。第一版不持久化 delta、不处理 `Last-Event-ID`，客户端断开会取消当前 Agent。

## Session 详情响应

统一响应信封中的 `data` 包含 `agent_name`、`turn_count` 以及当前详情页的 `turns` / `turn_total`。详情接口字段示例：

```json
{
  "session_id": "session_123",
  "agent_id": "agent_123",
  "agent_name": "研究助手",
  "title": "请总结这篇文章",
  "turn_count": 1,
  "created_at": 1791547200000,
  "updated_at": 1791547260000,
  "turns": [
    {
      "turn_id": "turn_456",
      "turn_index": 1,
      "status": "completed",
      "query": {"blocks": [{"type": "text", "text": "请总结这篇文章"}]},
      "answer": {
        "blocks": [{"type": "text", "text": "总结如下……"}],
        "tool_calls": []
      },
      "usage": {"input_tokens": 100, "output_tokens": 50, "total_tokens": 150},
      "error_code": null,
      "error_message": null,
      "started_at": 1791547200000,
      "completed_at": 1791547260000
    }
  ]
}
```

`answer.tool_calls` 存在时，前端展示工具名称、参数、结果、状态和耗时。`error_code` 是机器可读分类，`error_message` 只返回脱敏用户提示；不包含 `retryable`。Debug 事件不会出现在这里。

正式与 Debug 使用相同的 Redis conversation session/turn/message JSON 结构。示意：

```json
{
  "session_id": "session_123",
  "conversation_type": "published",
  "turns": [{
    "turn_id": "turn_456",
    "turn_index": 1,
    "status": "completed",
    "messages": [{
      "message_id": "turn_456:user",
      "role": "user",
      "blocks": [
        {"type": "text", "text": "总结文件"},
        {"type": "file", "file_id": "file_123"}
      ]
    }, {
      "message_id": "turn_456:assistant",
      "role": "assistant",
      "blocks": [{"type": "text", "text": "文件摘要……"}]
    }],
    "attachments": [{
      "file_id": "file_123",
      "filename": "report.txt",
      "mime_type": "text/plain",
      "size": 1200,
      "object_key": "sessions/session_123/attachments/file_123",
      "block_index": 1
    }],
    "persistence_status": "persisted"
  }]
}
```

正式 turn 先写 Redis，再由请求 UoW 提交 SQL；Redis commit callback 在成功后标记 `persisted`。若数据库 commit 失败，仅写 error 日志，Redis 中保留 staged 消息；Session 正式历史接口仍以数据库记录为准。
