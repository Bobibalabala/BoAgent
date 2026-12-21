## Why

正式 H5 和 Agent Debug 界面已经保存并发送图片附件，但用户上传图片的内容访问路由未注册，导致消息回显请求返回 404。与此同时，Debug 输入区没有展示待发送图片的本地预览，用户无法确认选择的图片是否正确；这使图片输入和会话调试都缺少可验证的反馈。

## What Changes

- 注册用户上传附件的鉴权内容 GET 路由，使已授权的图片附件可以在正式会话、Debug 会话和正式会话历史中加载。
- 保持附件访问的 owner、Agent、Session 和 debug/published 模式边界，不暴露对象存储 key 或供应商 URL。
- 为 Debug 面板待发送的图片附件增加基于本地 `File` 的预览、文件名、大小、上传状态和移除操作展示。
- 保证 Debug 已发送消息继续通过附件内容 API 回显图片，并覆盖上传、预览和历史恢复相关路径。
- 核对生成图片 `asset_id` 的 `/assets/{asset_id}/content` 404 边界，补充验证或测试；不在没有复现证据时改变生成资产协议。
- 补充后端路由测试、前端服务测试、Debug 组件测试和正式会话图片展示测试。

## Capabilities

### New Capabilities

- `image-attachment-preview`: 定义正式 H5 和 Debug 界面中用户上传图片的授权内容加载、待发送本地预览和已发送消息回显行为。

### Modified Capabilities

- `session-attachments`: 扩展附件内容访问要求，使用户上传图片和生成图片分别通过各自的授权内容路由提供访问。

## Impact

- 后端附件路由：`backend/boagent/modules/attachments/presentation/router.py`。
- 后端附件、Session 和 Debug 访问测试及相关 OpenSpec 测试规范。
- 前端附件服务：`frontend/apps/web/src/features/agents/attachment-service.ts`。
- Debug 对话组件：`frontend/apps/web/src/features/agents/components/DebugPanel.tsx`。
- 正式 H5 页面与现有图片展示测试：`frontend/apps/web/src/pages/chat.tsx`。
- 不新增数据库表、存储格式、外部依赖或生成图片资产协议。
