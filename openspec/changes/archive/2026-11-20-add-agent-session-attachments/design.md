## Context

Published execution 已持久化 Session/Turn，并通过 immutable Agent spec 的 `history_turns` 加载最近已完成轮次；debug execution 当前不持久化 Session/Turn，仅通过服务端 session ID 关联 SSE。AICore `HumanMessage` 当前为纯字符串，无法表达图片块。仓库已有私有 S3/MinIO 客户端和异步读写能力，模块架构要求对象 Key 由业务 domain 生成、数据库保存最终 Key、跨模块经 `modules/shared.py` capability 访问。

## Goals / Non-Goals

**Goals:**
- 正式会话的附件信息直接写入 `boagent_turns.attachments` JSON 列，不建立附件资产或引用表。
- Debug session、turn history 与 pending attachment metadata 放在 Redis，并设置 TTL；这些状态不写业务 SQL 表。
- 正式和调试输入均按 Agent 最近 N 个 completed turn 构造 LangChain 多模态上下文。
- 每轮最多 5 个附件，发送前可移除，图片预览需鉴权。

**Non-Goals:**
- 第一版不提供知识库/向量索引、OCR、PDF/Office 文档解析、任意 URL 导入、公开 S3 对象或跨 Session 资产引用。
- 不新增附件资产表、附件-turn 引用表或 debug session/turn 表；不在 BoAgent 内维护 provider 视觉能力矩阵。
- 不实现流式分片上传。

## Frontend Design

- 新增可复用的附件选择与待发送列表组件，正式聊天和 Agent 调试共用；支持文件选择、上传状态/失败重试、发送前移除、最多 5 项及可访问的限制反馈。
- 上传成功后保留服务端返回的 session/debug session ID 和 file ID；前端不得自行生成会话 ID。首次上传可创建服务端 Session，首轮 turn 使用同一 ID。
- 用户消息与附件元数据作为同一条 transcript 内容呈现；图片通过授权内容 API 加载缩略预览，文本文件显示文件名、类型和大小。附件超长名称需截断或换行，不得导致横向溢出。
- 历史恢复使用会话详情返回的附件元数据；图片预览按需加载，处理加载中、鉴权失败和资源缺失状态。清空/新会话时前端切换服务端 session identity，不将旧待发送附件带入新会话。
- 前端测试覆盖上传与发送状态机、5 项上限、附件移除、失败恢复、历史恢复、图片预览请求和 debug 重置；分别在桌面和窄屏验证交互布局。

## Backend Design

- 新增附件业务模块负责文件签名校验、S3 原件读写/授权预览和 Redis pending state，不建立附件或 turn-reference SQL 表。
- 正式会话通过 `boagent_turns.attachments` JSON 保存本轮附件元数据；query.blocks 保存有序用户输入和 file/image IDs。execution 经 `modules.shared` capability 读写正式 Turn 附件元数据。
- 正式与 Debug session/turn/message 在 Redis 使用相同 JSON 结构，附件存于所属 user message 的有序 blocks 和 turn 附件快照中。正式 turn 先写 Redis，再在同一请求中固化到 SQL；Redis 记录带 `persistence_status`（`pending`、`persisted` 或 `failed`）。SQL 是正式历史读取的权威来源，Redis 写入失败时不开始正式 turn，SQL 固化失败时不确认请求成功并将 Redis 记录标为失败。Debug 只写 Redis，执行上下文读取最近 N 个 completed turn。
- S3 对象使用正式 `sessions/{session_id}/attachments/{file_id}` 与 Debug `debug-sessions/{session_id}/attachments/{file_id}` 前缀。应用不维护对象 expiry index 或 cleanup worker；Redis TTL 只限制 pending metadata 与会话状态，正式 Session 软删除、Debug reset/TTL 都不删除 S3 对象。
- AICore 维持字符串 HumanMessage 兼容，新增有序结构化 blocks；执行层按窗口加载文本/图片，LangChain integration 转 provider payload。
- 后端测试覆盖 file validation、Redis/SQL ownership、Turn JSON、引用重用、历史窗口、上传补偿删除和 Debug reset。

## Decisions

1. **正式会话附件持久化**：在 `boagent_turns` 增加单个 nullable JSON 字段 `attachments`，保存该轮实际引用的附件元数据（file_id、文件名、MIME、size、object_key、block_index）。文件内容仍仅在 S3。后续 turn 复用文件时，当前 turn 自己的 `attachments` JSON 再保存一份引用快照，不创建附件资产/引用数据库表。Session detail 将该列与 query blocks 合并为前端展示数据，但不返回 object_key。应用不按 turn 引用情况自动删除对象；对象如需清理，由独立运维策略管理。替代方案是资产表加引用表，查询/去重更规整但本需求不需要独立文件管理生命周期。

2. **正式与 Debug 使用统一 Redis 消息结构**：Redis session 保存 turn 列表；每个 turn 含 turn_id/index、状态、query/answer messages 和各消息有序 blocks，附件快照属于上传它的 user message/turn。正式 turn 先写 Redis（pending），再由现有 UnitOfWork 固化到 SQL；SQL 提交后将 Redis 状态标为 persisted。Redis 是正式消息提交前的暂存与热态副本，SQL 仍是已确认正式历史的权威来源。Redis 不可用则拒绝开始正式 turn；SQL 固化失败则保留失败态供诊断，不向客户端确认成功，同一 turn_id 重试幂等。Debug 不写 SQL，Redis session 使用 24 小时滑动 TTL。替代方案是只写 SQL，会使两种会话格式和附件轮次归属不一致。

3. **S3 对象键与生命周期**：正式对象 key 为 `sessions/{session_id}/attachments/{file_id}`，Debug 对象 key 为 `debug-sessions/{session_id}/attachments/{file_id}`，均由服务端生成，用户文件名仅存 metadata。文件桶私有。应用不记录 S3 expiry index、不设置对象到期时间、不运行自动删除任务；正式 Session 软删除、Debug reset/TTL 和 Redis pending metadata 过期均不删除 S3 对象。对象如需清理，由应用外的运维策略独立管理。原始对象的 object key 不从 API 对外返回。

4. **上传/turn 分离与所有权校验**：multipart 上传先写 S3 并返回 file_id、服务端 session ID 和安全展示字段；正式会话首次上传由 sessions 创建正式 Session，Debug 首次上传创建 Redis debug session ID。Turn JSON 接收有序 blocks，附件 block 仅 file_id；服务端逐个查 Redis pending metadata 或从正式 Turn/Debug Redis turn snapshot 恢复信息，校验 owner、Agent、Session 和 MIME，再写正式 Turn.attachments 或 Redis Debug turn。每轮最多 5 个附件。发送前移除只影响 composer 草稿；pending metadata 过期不删除 S3 对象。

5. **文件类型和处理边界**：首版白名单为 UTF-8 `.txt`、`.md`、`.csv` 与 PNG/JPEG/WebP；由服务器检测内容，不信任客户端 MIME。单文件上限 10 MiB，文本上限 60,000 字符，图像像素上限 25,000,000。文本提取内容只缓存于 Redis 临时态或本轮读取过程，正式 turn JSON 只记元数据，不复制全文。图像只在当前请求或 history window 内下载。

6. **LangChain 多模态消息契约**：AICore HumanMessage 继续兼容字符串并增加结构化 content blocks；execution 将文本文件内容按 block index 注入文本块、图片 bytes 转成 `data:<mime>;base64,...` 的 `image_url` 标准块，传给 configured LangChain `BaseChatModel`。不按 provider 写分支、不让模型服务器访问本地 S3。若 integration/model 拒绝图像，执行层转换为安全稳定错误。

7. **历史窗口**：只读最近 N 个 completed turn，当前 turn 另算，failed/cancelled 不加入历史。正式 turn 按 turn index 查询 JSON attachments；debug 从 Redis completed turn history 查询。按 query blocks 的原始 block_index 合并文本和附件，超窗仅停止加载，不自动删除正式对象。

9. **图片历史显示**：history API 返回 file_id/name/MIME/size 的安全元数据。前端通过认证内容 endpoint 获取 blob URL，S3 bucket 永不公开；Response 设置正确 MIME、nosniff 与 private cache。

## Risks / Trade-offs

- [Redis TTL 不会删除 S3 对象] → 应用不自动删除 S3；对象长期保留，按独立运维策略管理。
- [正式 turn 附件 JSON 会重复保存复用附件的 metadata] → 每项只保存 file_id、name、mime_type、size、object_key 和 block_index；不保存二进制或文本全文。
- [debug history 暂存 Redis，缓存故障会丢失调试状态] → 仅 debug 和未发送 composer 状态接受此 trade-off；正式对话、Turn 与 attachment JSON 仍在数据库。
- [LangChain integrations 对 image_url/data URL 的转换差异] → 使用锁定版本的 LangChain 标准消息块测试，provider 拒绝时返回安全稳定错误，不维护 provider 能力猜测表。
- [历史窗口图片会反复读 S3 并重发给模型] → 只读取窗口内文件，限制附件数/大小/像素并记录实际读取与模型 usage。
- [S3、Redis 和 SQL 事务无法原子提交] → 正式 turn 先暂存 Redis，再写 SQL；SQL 成功后标记 persisted，失败保留失败态且不确认成功，同一 turn_id 重试幂等。上传写 S3 成功但 Redis metadata 写入失败时做单对象补偿删除。

## Migration Plan

1. 增加 `boagent_turns.attachments` JSON 列和 migration；不创建附件资产/引用表，也不迁移现有 Turn.query。
2. 部署附件 S3/Redis 用例和兼容旧 text-only turn API 的后端。
3. 发布正式聊天和 debug composer。
4. 回滚时关闭前端入口和新 turn block 输入；保留已增加的 nullable JSON 列及 S3 对象，不做破坏性 schema rollback。

## Open Questions

- S3 对象无应用级自动删除策略，存储成本与对象清理由部署方的独立运维策略负责。
