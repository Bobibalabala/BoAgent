## 1. 统一图像模型目录和 AICore provider adapters

- [x] 1.1 在 `core/aicore/media/image/` 建立 provider-neutral 图片协议、规范化结果类型和 adapter factory，接口覆盖生成、编辑和异步关闭。
- [x] 1.2 将现有 OpenAI-compatible 与 Google Gemini adapters 移入 `media/image/providers/` 并改为实现统一协议；补充官方 OpenAI adapter。
- [x] 1.2a 新增独立 xAI adapter，编辑请求不发送 OpenAI-compatible 专属字段 `n`、`size`、`quality`，并在模型管理 provider 中注册 `xai`。
- [x] 1.3 在模型目录新增统一 `image` model kind；旧 `image_generation` / `image_editing` kind 读时兼容，新建和更新只写 `image`。
- [x] 1.4 独立探测 `image_generation` 与 `image_editing` operations；图片 operation 每次探测均按结果覆盖，只有 `supported=true` 才写入 confirmed capabilities。
- [x] 1.5 管理员能力确认按 operation 分别校验探测证据，并增加跨 provider/partial probe 测试。
- [x] 1.6 模型管理表单和探测结果面板使用统一 image model kind 并展示两项独立 capability。
- [x] 1.7 Agent role 按模型 ID 绑定；runtime 从模型目录记录解析 provider、model name、API Key 和 base URL 并调用 image adapter factory。
- [x] 1.8 将 `google-genai` 声明为直接依赖并同步 `backend/uv.lock`；Google 自定义 `base_url` 在探测与运行时一致使用。
- [x] 1.9 为三类 adapter 增加离线测试，覆盖协议参数映射、响应解析、错误脱敏、资源关闭和 provider factory 分派。

## 2. 资产解析与编辑工具

- [x] 2.1 实现按 `asset_id` 查询正式/Debug Session Turn assets 的模块端口，不预加载或扫描历史图片。
- [x] 2.2 实现服务端资产校验：owner、Agent、Session/DebugSession、MIME、大小和私有 object key namespace；找不到资产时返回稳定 missing-resource 错误。
- [x] 2.3 新增 `image_editing` 内置工具及参数 schema，使 Agent 可以传递编辑 prompt 和 `asset_id`/受控图片引用。
- [x] 2.4 将编辑工具接入 `media.image` factory，仅在编辑 capability 已确认时装配并释放 provider 资源。
- [x] 2.5 复用 `GeneratedAssetService` 保存编辑结果，记录 `source=image_editing`、源资产关联和当前 Turn asset metadata，不覆盖原图。
- [x] 2.6 增加编辑工具成功、空 prompt、非法 asset、越权 asset、provider 失败和连续编辑测试。

## 3. 正式会话历史上下文

- [x] 3.1 扩展正式 Turn 历史消息恢复逻辑，将已持久化的 tool calls、结构化 arguments、tool results 和最终助手文本恢复为 runtime 原生消息顺序。
- [x] 3.2 恢复工具结果中的安全 image metadata，包括 `asset_id`、filename、MIME 和工具调用关联；禁止恢复 provider secrets、object key 和图片 bytes。
- [x] 3.3 为正式 Turn 提供按 `asset_id` 解析历史生成资产的能力，编辑工具按需读取目标对象，不预加载全部历史图片。
- [x] 3.4 增加正式会话历史测试：工具调用恢复、asset_id 可见、history window 边界、失败/取消 Turn 排除、无图片 bytes 读取。

## 4. Debug 会话历史上下文

- [x] 4.1 让 Debug Redis turn/message 的工具调用和结果 metadata 与正式会话使用同一可恢复结构。
- [x] 4.2 为 Debug Turn 提供按 `asset_id` 解析历史生成资产的能力，编辑工具按需读取目标对象，并保持 24 小时 TTL、owner/Agent/session 隔离。
- [x] 4.3 增加 Debug 测试：工具历史恢复、asset_id 延续、跨 session/owner 拒绝、history window 边界和 reset/expire 行为。

## 5. API、前端与文档

- [x] 5.1 确认并更新 Session/Turn API 和 SSE 的安全 image block、tool call result schema，确保编辑结果复用现有展示和下载链路。
- [x] 5.2 在 Agent Debug/正式对话中展示 `image_editing` 工具状态和编辑结果，复用已有图片展示、加载和下载组件。
- [x] 5.3 更新 `docs/modules/attachments/`、`docs/modules/sessions/` 及相关模型/执行文档，记录编辑目标范围和禁止的历史/跨会话引用。
- [x] 5.4 补充前端 API、消息展示和编辑结果行为测试；确认多图场景由 Agent 处理且不新增客户端 object key 传递。

## 6. 验证

- [x] 6.1 运行后端导入检查 `backend/.venv/bin/python scripts/check_imports.py` 并修复问题。
- [ ] 6.2 运行后端非集成测试 `backend/.venv/bin/python -m pytest tests/ -m "not integration" -v --tb=short`。
- [x] 6.3 运行前端相关测试和构建检查，确认正式会话、Debug 会话和历史恢复没有回归。
