## Context

用户上传附件和模型生成图片使用两种不同的资源身份：上传图片以 `file_id` 记录在 Turn 的 `attachments` 中，生成图片以 `asset_id` 记录在 Turn 的 `assets` 中。前端已经分别实现了 `/attachments/{file_id}/content` 和 `/assets/{asset_id}/content` 的 URL 构造，但后端 `get_attachment_content()` 缺少 FastAPI GET 路由装饰器，导致上传图片内容请求无法命中路由。

正式 H5 页面已经有待发送图片的本地 `ObjectURL` 预览和已发送附件加载逻辑。Agent Debug 面板只在发送后尝试加载附件图片，待发送区域仅显示文件名和大小。Debug 上传附件已由 Redis 会话按 owner、Agent、session 隔离，内容路由可复用现有的 `debug` / `published` 授权分支。

本变更涉及后端附件路由、正式 H5 与 Debug UI 以及测试，重点是恢复既有协议的完整实现，不引入新的存储或 API 认证机制。

## Goals / Non-Goals

**Goals:**

- 注册并测试用户上传图片的授权内容路由。
- 让正式 H5、Debug 会话和正式会话历史能够通过现有附件 metadata 加载用户上传图片。
- 让 Debug 输入区在上传期间和上传完成后展示选中图片的本地预览，并保留上传失败和移除状态。
- 正确管理本地 `ObjectURL` 的创建和释放，避免预览重复创建或泄漏。
- 验证生成图片 asset 内容路由对已登记资产可用，并为未登记或越权 asset 保持非披露的 404 行为。

**Non-Goals:**

- 不改变用户附件的对象 key、Redis/SQL metadata、TTL 或 Session/Turn 数据结构。
- 不把用户上传附件转换成生成图片 asset，也不合并 `file_id` 与 `asset_id` 两套访问协议。
- 不改变 Agent 生成图片、图片编辑或 SSE 事件协议；仅在测试中验证 asset 404 边界。
- 不新增匿名访问、公开 URL、签名 URL 或前端绕过鉴权的资源接口。
- 不支持文本附件的内容预览扩展；文本附件继续显示文件信息。

## Decisions

### 1. 为现有函数补充附件内容路由

在 `backend/boagent/modules/attachments/presentation/router.py` 的 `get_attachment_content()` 前添加 `@router.get('/{session_id}/attachments/{file_id}/content')`。保留函数已有的 owner、Agent、Session 和 `mode` 校验，以及 published 过期附件的 formal snapshot 回退逻辑。

选择补路由而不是修改前端 URL，是因为前端 URL 已与附件资源语义和历史测试一致，后端函数也已经实现了完整行为。额外增加一个新接口会造成重复鉴权和路径分叉。

### 2. 维持 file attachment 与 generated asset 的 URL 分流

用户上传图片使用 `/attachments/{file_id}/content`，生成图片使用 `/assets/{asset_id}/content`。前端不得根据 ID 字符串猜测资源类型，也不得用 asset 路由作为附件路由的 fallback。消息恢复时继续依据 `attachments` metadata 渲染用户图片，依据答案中的 `image` block 渲染生成图片。

选择显式分流，是因为两类资源的权限解析、存储命名空间和生命周期不同；统一成一个模糊资源接口会扩大越权和错误回退风险。

### 3. Debug 待发送预览复用正式 H5 的本地文件预览模式

在 `DebugPanel` 中抽取或实现与正式 H5 等价的 pending attachment 展示：当 `File.type` 以 `image/` 开头时创建 `URL.createObjectURL(file)`，显示受稳定尺寸约束的缩略图、文件名、大小、上传状态和移除按钮；非图片附件继续显示文件图标和文件信息。

预览直接使用浏览器内存中的 `File`，不等待服务端上传成功，因此上传中也能反馈用户选择的图片。组件卸载或文件变化时释放 URL；已发送消息使用服务端鉴权加载的 Blob URL，两者生命周期分开管理。

不直接复用 `PendingAttachment` 组件文件，是因为该组件当前是 `chat.tsx` 的页面私有实现；本次可以先保持修改范围清晰，只有在测试或实现显示出重复维护成本时才抽取共享组件。

### 4. 保持已发送消息的服务端鉴权加载

正式 H5、Debug 和会话历史继续通过 `attachmentService.loadImage()` 获取 Blob，再交给 `<img>` 渲染。请求携带 Bearer Token 和正确的 `mode`，组件在加载失败时显示稳定的失败状态而不暴露后端错误详情。

不把对象 URL 直接写入消息数据，也不将 token 拼接到 `<img src>`，以保持现有鉴权边界和历史恢复格式。

### 5. 将 asset 404 作为授权与登记契约测试

补充后端测试验证：已登记且属于当前 owner/Agent/Session 的 generated asset 能通过 `/assets/.../content` 返回图片；不存在、未登记、跨 owner 或跨 Agent 的 asset 返回非披露 404。若复现发现流式完成事件携带的 asset 没有进入当前 Turn `assets`，再在实现阶段修复登记时序；本设计不预先改变生成资产注册逻辑。

选择先测试契约，是为了区分当前已确认的附件路由缺失和可能独立存在的生成资产登记问题，避免用宽松 fallback 掩盖资产归属错误。

## Risks / Trade-offs

- [本地 ObjectURL 在高频选择/移除时泄漏] → 在 effect cleanup 和非活动异步分支中释放 URL，并增加组件测试验证清理行为。
- [附件内容路由恢复后暴露错误 Session 的资源] → 复用现有 owner、Agent、Session 校验，不接受客户端提供的对象 key，并覆盖跨 scope 404 测试。
- [Debug 与正式 H5 的待发送 UI 继续存在少量重复] → 先沿用各页面现有样式和行为，避免为一个小修复引入跨页面组件重构。
- [生成 asset 在 SSE 事件到达时尚未持久化] → 保留生成图片加载的现有短暂重试，补充 asset 登记/内容访问测试，只有确认时序缺陷后才调整后端保存顺序。
- [历史中的旧附件 metadata 不完整] → 前端保留文件信息或加载失败状态，后端继续使用正式 Turn snapshot 回退，不伪造内容。

## Migration Plan

1. 先添加附件 GET 路由和后端路由/授权测试。
2. 增加 Debug 待发送图片本地预览及前端组件测试。
3. 运行后端导入检查、非集成测试和前端相关测试。
4. 使用正式 H5 与 Debug 手工验证：上传图片、发送、连续对话、恢复历史，以及生成图片 asset 加载。
5. 若验证通过，直接随应用发布，无数据库迁移和存储迁移。若出现回归，可回滚路由和 Debug UI 改动；已有对象和 metadata 无需清理。

## Open Questions

- 需要在实现验证阶段确认用户报告中的 `/assets/.../content` 404 是否来自生成图片消息，还是前端将上传图片错误解析成了 asset；当前代码显示两条路径语义不同，暂不通过 ID 兼容处理。
- 是否将正式 H5 与 Debug 的待发送附件卡片抽成共享组件，取决于本次实现后的重复代码规模和现有测试成本。
