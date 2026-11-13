# sessions API

前缀：`/api/v1/sessions`。所有接口需要登录，Session 只能由所属用户访问。

## 路由

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/sessions` | 当前用户的 Session 列表，可按 `agent_id`、创建时间范围筛选并分页 |
| GET | `/api/v1/sessions/{session_id}` | Session 详情及按 `turn_index` 排序的 Turn 历史 |
| DELETE | `/api/v1/sessions/{session_id}` | 软删除 owned Session |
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

## Published turn 请求体

```json
{
  "message": "请总结这篇文章",
  "session_id": "session_123",
  "turn_id": "turn_456",
  "version": "published"
}
```

当前文本请求由服务端转换为：

```json
{
  "blocks": [
    {"type": "text", "text": "请总结这篇文章"}
  ]
}
```

后续多模态输入使用有序 blocks，例如 `{type: "image", file_id, mime_type}` 或 `{type: "file", file_id, mime_type, name}`。请求方不能覆盖 Agent published snapshot 中的 `agent_config.context.history_turns`。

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

`answer.tool_calls` 存在时，前端展示工具名称、参数、结果、状态和耗时。`error_code` 是机器可读分类，`error_message` 只返回脱敏用户提示；不包含 `retryable`。debug 事件不会出现在这里。
