# execution API

前缀：`/api/v1/agents/{agent_id}/turn`。所有路由需要登录；普通用户只能执行自己的 Agent，管理员可执行所有未删除 Agent。

## 当前实现状态

当前已实现 draft 调试和 published SSE 流式执行，使用 JWT 和 Agent 所有权校验。会话、消息、turn 和运行记录尚未持久化；`session_id` 仅用于请求与事件关联。


| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/{agent_id}/turn/debug` | 使用 Agent 的 draft spec 执行调试 turn，并通过 SSE 返回事件 |
| POST | `/{agent_id}/turn/stream` | 固定使用 Agent 的 published spec 执行 turn，并通过 SSE 返回公开事件 |

两个接口共用同一套 Agent 装配、上下文构建和运行事件转换流程。Agent 装配从 spec 创建 AICore 模型和 AgentRuntime；`prompt` 在每轮请求前由上下文管理器组织，不参与 Agent 实例构建。

当前支持模型和 Agent 装配；绑定 Skill 会通过 Agent workspace 的 `/skills/` 只读命名空间，以已物化的本地真实文件提供浏览、搜索和读取。写入/编辑 Skill 路径会被拒绝。`tools`、`mcps` 是否可用由对应装配能力决定；尚不支持的非空资源配置会明确拒绝。Agent prompt 会提示其在相关任务中先浏览 `/skills/` 并阅读对应 `SKILL.md`。服务启动时需要成功完成 Skill 全量同步后才进入服务状态。

## 请求体

```json
{
  "message": "你好，请介绍一下自己",
  "session_id": "session.example",
  "version": "published",
  "turn_id": "turn.client.1"
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `message` | string | 是 | 当前用户输入 |
| `session_id` | string | 否 | 对话关联标识；缺失时服务端生成 |
| `version` | `published` | 否 | 只接受 `published`；debug 路由固定使用 draft spec，stream 路由固定使用 published spec |
| `turn_id` | string | 否 | 客户端追踪字段；当前不承担幂等或恢复职责 |

`session_id` 当前只用于关联同一对话的请求和事件，不代表服务端已保存上下文。相同 `session_id` 的后续请求不会自动加载历史消息。

## Skill 本地目录

服务启动时依据 Skill 数据库记录中的文件 manifest，从对象存储完整同步有效 Skill 至 `SKILL_STORAGE_DIR` 配置的持久化本地目录（默认 `.data/skills`）。同步使用同文件系统 staging 目录和目录替换；若同步失败，服务启动失败，不接受请求。Skill 创建、文件新增/替换/删除后会重新物化该 Skill；Skill 删除后清理本地目录。部署必须保证此目录可写、持久且容量充足；每个应用进程/容器都应在接流量前完成同步。

Agent 绑定的 Skill 与 `workspace_enabled` 独立：Agent 始终通过既有的一套文件工具访问 `/skills/<skill_id>/...` 只读目录；workspace 开启时同一套工具额外访问普通 Session 读写目录。Agent spec/Pprompt catalog 包含每项 Skill 的 ID、名称、描述和 `/skills/<skill_id>/SKILL.md` 入口路径；模型按需调用现有 read_file 渐进式读取，不预先注入全文。`SKILL.md` frontmatter 的 name/description 在 Skill 管理变更时同步到数据库索引，运行时不逐轮重读入口文件。服务启动时需要成功完成 Skill 全量同步后才进入服务状态。


响应头：

```text
Content-Type: text/event-stream
Cache-Control: no-cache
X-Accel-Buffering: no
```

每个事件使用：

```text
event: turn.chunk
id: run.example:2
data: {"schema_version":1,"event_id":"run.example:2","run_id":"run.example","session_id":"session.example","seq":2,"kind":"message.delta","data":{},"timestamp":"2026-10-07T00:00:00.000Z"}
```

JSON envelope 字段：

```json
{
  "schema_version": 1,
  "event_id": "run.example:2",
  "run_id": "run.example",
  "session_id": "session.example",
  "seq": 2,
  "kind": "message.delta",
  "data": {},
  "timestamp": "2026-10-07T00:00:00.000Z"
}
```

`seq` 在一次 `run_id` 内严格递增，`id` 与 `event_id` 相同。当前不处理 `Last-Event-ID`，不支持断点恢复、事件重放或断线自动重试；客户端重新请求会创建新的 `run_id`。

## 事件类型

- `run.started`：包含 `agent_id`、`agent_type` 和 spec 版本。
- `message.started`：包含 assistant `message_id`。
- `message.delta`：包含 `message_id`、`role`、`content_delta`，debug 模式按策略允许 `reasoning_delta`。
- `message.completed`：包含完整 AI 内容、tool calls 和 `finish_reason`。
- `usage`：包含 `input_tokens`、`output_tokens`、`total_tokens`、可选 `reasoning_tokens` 和 `final`。
- `tool.call.delta`：包含工具调用 ID、序号、名称和 JSON 参数片段。
- `tool.call.completed`：包含完整工具名称和结构化参数。
- `tool.message`：包含工具调用关联 ID、结果内容和 `completed`/`failed` 状态。
- `run.completed`：表示本轮成功结束。
- `run.failed`：包含脱敏的错误码、消息和 `retryable`。
- `run.cancelled`：表示运行已取消。

当前工具未装配，因此正常情况下不会产生工具事件；协议预留这些事件供后续资源管理能力使用。

## 安全与限制

spec 的 `model.api_key` 是加密密文。execution 只在模型创建边界解密，明文和密文均不得出现在 SSE、日志、HTTP 错误或调试诊断中。debug 也不默认返回完整 prompt 或私有 reasoning。

服务端在客户端断开时尝试取消本轮 Agent 运行并释放资源；如果连接已经断开，不保证 `run.cancelled` 能够送达。
