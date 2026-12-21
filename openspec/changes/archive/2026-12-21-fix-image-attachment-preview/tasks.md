## 1. 后端附件访问

- [x] 1.1 为 `get_attachment_content()` 注册 `GET /{session_id}/attachments/{file_id}/content` 路由，保持现有 published/debug 鉴权、snapshot 回退和图片 MIME 校验逻辑
- [x] 1.2 增加后端测试，验证已授权 published 图片附件能够返回图片内容和正确媒体类型
- [x] 1.3 增加后端测试，验证已授权 debug 图片附件能够返回图片内容，并拒绝未知、跨 owner、跨 Agent、跨 Session 和不支持的 mode
- [x] 1.4 增加或完善 generated asset 内容访问测试，验证已登记 asset 可访问、未知或越权 asset 返回非披露 404，并记录是否复现 SSE 登记时序问题

## 2. Debug 图片预览

- [x] 2.1 在 `DebugPanel` 中为待发送图片附件增加本地 `ObjectURL` 预览、文件名、大小、上传状态和移除操作
- [x] 2.2 确保 Debug 待发送预览在文件变化、移除和组件卸载时释放本地 URL，非图片附件保持现有文件信息展示
- [x] 2.3 增加 Debug 组件测试，覆盖图片预览、上传中/失败状态、移除操作和已发送附件通过 `mode=debug` 加载

## 3. 正式会话与历史回显

- [x] 3.1 核对并补充正式 H5 消息附件测试，验证用户上传图片使用 attachment content endpoint，而生成图片继续使用 asset content endpoint
- [x] 3.2 核对并补充 published Session 历史图片测试，验证附件 metadata 恢复后能够加载图片且失败状态不泄露内部错误
- [x] 3.3 如 asset 404 测试确认存在登记时序缺陷，仅在当前变更范围内修正 asset 登记/完成事件顺序，并补充回归测试；若未复现则保留现有生成资产协议

## 4. 验证与文档

- [x] 4.1 运行后端导入检查和非集成测试，修复本变更引入的失败
- [x] 4.2 运行前端附件、DebugPanel、Chat 和 Sessions 相关测试及类型/构建检查
- [x] 4.3 手工验证正式 H5 与 Debug：选择图片预览、上传、发送后回显、连续对话、历史恢复，以及生成图片 asset 加载行为
- [x] 4.4 对照 `image-attachment-preview` 和 `session-attachments` 规格检查实现与测试覆盖完整性
