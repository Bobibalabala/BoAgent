## Why

Agent 对话目前只能提交文本，用户无法在正式会话或调试工作区中上传并引用文本文件和图片。附件应保留在私有 S3；正式轮次只持久化该轮附件信息，debug 会话和待发送附件则属于临时状态，可通过 Redis TTL 管理，避免引入过多业务表。

## What Changes

- 新增正式会话附件上传、授权图片读取和正式附件 S3 生命周期管理；正式对象键为 `sessions/{session_id}/attachments/{file_id}`，Debug 对象键为 `debug-sessions/{session_id}/attachments/{file_id}`。
- 为 `boagent_turns` 增加一个 JSON `attachments` 字段，保存本轮附件列表及 `file_id`、文件名、MIME、大小、S3 `object_key` 和 block index；复用文件时只在新 turn 重复保存元数据，不复制 S3 对象。
- 正式与 Debug 会话均使用统一的 Redis session/turn/message JSON 结构，附件归属具体消息/轮次；正式 turn 先写 Redis 再固化到数据库，Debug 状态只存 Redis 并设 TTL。
- 所有 S3 附件对象都不由应用设置存储期限或自动删除；Redis TTL 只作用于待发送 metadata 和会话状态，Session 软删除与 Debug reset 只影响数据库/Redis 状态。
- 聊天与 Agent 调试界面支持附件选择、发送前移除、单轮最多 5 个附件、历史展示和受权图片预览。
- 扩展 AICore HumanMessage 为 LangChain 标准多模态 content blocks，由现有 LangChain ChatModel integration 负责 provider 映射。

## Capabilities

### New Capabilities
- `session-attachments`: S3 文件存储、正式 turn 附件 JSON、Redis 临时会话状态、上下文读取与授权预览。

### Modified Capabilities
- `published-agent-sessions`: 正式 turn 保存附件 JSON，并按最近 N 个 completed turn 构建附件上下文。
- `agent-turn-api`: published/debug turn 接受有序 text/file/image blocks，并使用对应持久化机制保存状态。
- `agent-editor-debug-workspace`: 调试附件及历史放入 Redis session state，不写正式 Session/Turn。

## Impact

### 后端设计范围
- 修改 `boagent_turns`，新增 JSON 附件字段及 migration；新增附件 module 处理校验、S3 读写/预览和 Redis pending state，不建附件或引用数据库表。
- `sessions`、`execution` 经共享 capability 读写统一 Redis turn，并将正式 turn 固化到数据库；Debug 状态由 execution 使用 Redis 保存。
- 不运行 S3 lifecycle cleanup worker；Redis 不保存 S3 object expiry index。附件原件只由私有 S3 保存，不随 Session 软删除或 Redis metadata 到期自动删除。

### 前端设计范围
- 正式聊天和 Agent 调试共用附件 composer，支持上传进度、失败、移除、最多 5 项、图片预览和会话历史展示。
- 上传响应提供服务端 session ID；debug session ID、turn history 与附件草稿由 Redis 支持的 API 管理。

### 共同约束
- 原文件只存 S3；数据库只在正式 turn 附件 JSON 保存附件元数据和 object key，Redis 保存会话及 pending metadata 临时状态。
- 禁止公开对象、客户端指定 object key 和永久 URL；文本/图片均有服务端大小及内容限制。
