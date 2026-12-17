# attachments API

前缀：`/api/v1/agents/{agent_id}/sessions`。所有接口需要登录。附件只允许所有者在所属 Agent 与 opaque Session 范围内访问；API 不返回 S3 object key 或永久 URL。

## 路由

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/v1/agents/{agent_id}/sessions/attachments` | multipart 上传；`mode=published` 默认，支持 `published`/`debug` form field |
| POST | `/api/v1/agents/{agent_id}/sessions/attachments?mode=debug` | 上传 draft 调试附件；首次上传创建隔离 DebugSession 并返回 server-issued ID |
| GET | `/api/v1/agents/{agent_id}/sessions/{session_id}/attachments/{file_id}/content?mode=debug` | 鉴权后读取 debug 图片内容 |
| GET | `/api/v1/agents/{agent_id}/sessions/{session_id}/attachments/{file_id}/content` | 鉴权后读取正式会话图片内容 |
| DELETE | `/api/v1/agents/{agent_id}/debug-sessions/{session_id}` | 清空隔离调试会话 Redis 状态；不删除 Debug S3 对象 |
| POST | `/api/v1/agents/{agent_id}/turn/debug` 或 `/turn/stream` | turn 请求提交有序 `blocks`；最多 5 个 file/image blocks |

## 上传

`POST /api/v1/agents/{agent_id}/sessions/attachments` 使用 `multipart/form-data`，字段：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file` | file | 是 | 单个 TXT、MD、CSV、PNG、JPEG 或 WebP |
| `mode` | `published` 或 `debug` | 否 | 决定关联正式 Session 或隔离 DebugSession |
| `session_id` | string | 否 | 当前 mode 已有的服务端 session ID；省略时创建对应类型 session |

当前限制：单文件最大 10 MiB；文本 UTF-8 且最多 60,000 字符；图片不超过 25,000,000 像素。服务端校验文件签名/解码，忽略客户端 MIME。图片响应只由鉴权内容路由代理，禁止公开 S3 对象。

成功响应 `data`：

```json
{
  "file_id": "file_123",
  "session_id": "session_123",
  "filename": "report.txt",
  "mime_type": "text/plain",
  "size": 1200
}
```

正式对象 key 为 `sessions/{session_id}/attachments/{file_id}`，Debug 对象 key 为 `debug-sessions/{session_id}/attachments/{file_id}`。客户端只提交 `file_id`，不得提交 object key。Redis 中待发送 metadata 按 TTL 过期；S3 对象没有应用级到期时间，Session 软删除、Debug reset 或 Redis metadata 过期都不会删除对象。

## Turn 附件 blocks

Turn body 使用有序 query blocks，附件内容不会复制到 query：

```json
{
  "blocks": [
    {"type": "text", "text": "先看附件"},
    {"type": "image", "file_id": "file_123"},
    {"type": "text", "text": "再回答"}
  ],
  "session_id": "session_123"
}
```

`blocks` 支持 `text`、`file`、`image`，附件块只提交 `file_id`；服务端从对象 metadata 验证 MIME 并回填 display metadata。单轮最多 5 个附件。附件可以在同一正式 Session 或 Debug session 后续 turn 重复引用；正式会话附件不跨 Debug session 共用。历史上下文只解析 Agent 配置 `history_turns` 窗口内的已完成 turn。正式与 Debug Redis session 使用统一 `turn.messages[]` 结构，user message 的有序 blocks 包含该轮附件引用，turn 同时保存附件快照；正式 turn 先 stage 到 Redis，再按请求 UoW 固化到 SQL，DB commit 失败记录 error 日志，Redis staged 消息保留。DebugSession/Turn 只缓存在 Redis TTL key 中，不创建 Debug SQL 表；正式 turn 的附件信息还保存于 `boagent_turns.attachments` JSON 字段。Redis pending metadata 会过期，但应用不自动删除任何 S3 对象；Debug reset 和正式 Session 软删除都只更新会话状态。

图片编辑工具接收 Agent 从历史工具结果中选出的生成 `asset_id`，按 owner、Agent、Session/DebugSession 查询 Turn.assets 后才读取私有图片内容；不会预加载或扫描全部历史图片。图片模型 provider 独立决定协议：OpenAI-compatible 调用 `/images/edits`，Google provider 使用官方 `google-genai` SDK 的 Gemini `generate_content` 多模态请求。找不到当前会话资产时返回 `image resource not found`，不调用图片 provider。


图片内容接口返回经验证的 `Content-Type`、`Content-Disposition: inline`、`X-Content-Type-Options: nosniff` 和 `Cache-Control: private, max-age=60`。无权限资源以不泄露存在性的 404 响应。
