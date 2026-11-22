# execution API

前缀：`/api/v1/agents/{agent_id}/turn`。所有路由需要登录；普通用户只能执行自己的 Agent，管理员可执行所有未删除 Agent。

## 当前实现状态

当前已实现 draft 调试与 published SSE 执行。Published Session/Turn 保存在 `sessions` 模块；debug Session/Turn 保存在独立 debug 表，不出现在正式会话列表。两种执行均使用 JWT 与 Agent 所有权校验，Turn query 保存有序文本/附件引用 block，文件内容仅在执行时按历史窗口加载。


| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/{agent_id}/turn/debug` | 使用 Agent 的 draft spec 执行调试 turn，并通过 SSE 返回事件 |
| POST | `/{agent_id}/turn/stream` | 固定使用 Agent 的 published spec 执行 turn，并通过 SSE 返回公开事件 |

两个接口共用同一套 Agent 装配、上下文构建和运行事件转换流程。Agent 装配从 spec 创建 AICore 模型和 AgentRuntime；`prompt` 在每轮请求前由上下文管理器组织，不参与 Agent 实例构建。

## Workspace 文件接口

Debug Session 的 workspace 文件由 execution 路由提供，需登录并验证 Agent 所有权及 Redis DebugSession 的 owner/Agent 归属。仅允许访问仍有效的 server-issued debug session；reset/TTL 后即使本地目录尚存也不能经 API 访问。列表与内容直接从对应 `workspaces_debug/{owner_id}/{agent_id}/{session_id}` 目录读取，不写入 SQL。

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/agents/{agent_id}/debug-sessions/{session_id}/workspace/files` | 列出当前 debug workspace 的普通文件 |
| GET | `/api/v1/agents/{agent_id}/debug-sessions/{session_id}/workspace/files/content?path=<relative_path>` | 读取支持预览的文本/图片，其他类型以附件下载 |

列表 metadata 仅包含相对 `path`、`name`、`size`、`media_type`、`modified_at`，最多列出 1000 个文件。内容读取限 25 MiB；拒绝绝对路径、`..`、反斜杠、符号链接、目录和 workspace 外路径。inline 仅允许 `text/plain`、`text/markdown`、`text/csv`、PNG、JPEG、WebP，HTML/SVG 及其他 MIME 强制下载，响应带 `nosniff` 与 `private, no-store`；请求可传 `download=true` 强制下载。用户上传附件对象与 `/skills/` 不在此列表中。Debug workspace 目录不因本接口或会话过期自动清理。

当前支持模型和 Agent 装配；绑定 Skill 会通过 Agent workspace 的 `/skills/` 只读命名空间，以已物化的本地真实文件提供浏览、搜索和读取。写入/编辑 Skill 路径会被拒绝。`tools`、`mcps` 是否可用由对应装配能力决定；尚不支持的非空资源配置会明确拒绝。Agent prompt 会提示其在相关任务中先浏览 `/skills/` 并阅读对应 `SKILL.md`。服务启动时需要成功完成 Skill 全量同步后才进入服务状态。

## 请求体

```json
{
  "blocks": [
    {"type": "text", "text": "先阅读说明"},
    {"type": "file", "file_id": "file.1"},
    {"type": "text", "text": "再分析图片"},
    {"type": "image", "file_id": "file.2"}
  ],
  "session_id": "server-issued-session",
  "version": "published",
  "turn_id": "turn.client.1"
}
```

兼容的 text-only 请求可以继续使用 `message`；新请求使用有序 `blocks`，不能同时提交 `message`。block 支持 `text`、`file`、`image`，最多 5 个附件；附件 block 只允许 `file_id`，MIME/文件名由服务器读取元数据，不信任客户端声明。单轮附件总数由后端和前端共同限制为 5。

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `blocks` | object[] | 与 `message` 二选一 | 当前用户有序文本与附件引用 |
| `message` | string | 与 `blocks` 二选一 | 兼容旧 text-only 请求 |
| `session_id` | string | 否 | published Session 或 Redis DebugSession ID；缺失时按请求类型服务端创建 |
| `version` | `published` | 否 | 仅 stream 接受 `published`；debug 固定执行 draft |
| `turn_id` | string | 否 | published 客户端追踪字段；debug turn ID 由服务端生成 |

已完成历史只加载 Agent 配置的最近 N 个 turn（默认 10，平台最大 50）；failed/cancelled 不进入历史。超出窗口的附件仍持久化，不读取给模型。debug history 与 published history 隔离。`turn.started` 返回 server-issued `session_id` 和 `turn_id`。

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
