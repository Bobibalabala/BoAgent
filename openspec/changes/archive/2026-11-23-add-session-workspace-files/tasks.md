## 1. Workspace 文件服务与安全 API

- [x] 1.1 为 workspace 文件列表、元数据和内容读取定义应用层能力，复用现有 Session workspace resolver，并支持按 debug/published 模式解析根目录
- [x] 1.2 实现有界递归文件列表及相对路径安全校验，拒绝路径穿越、符号链接逃逸、目录读取和 Skills/附件目录
- [x] 1.3 新增 debug workspace 列表与文件内容 API，并对每次请求校验 Agent 所有权及有效 DebugSession owner/Agent 归属
- [x] 1.4 新增 published workspace 列表与文件内容 API，并对每次请求校验 active Session owner/Agent 归属
- [x] 1.5 实现受支持文本/图片的安全 inline 响应及其他文件的安全下载响应，限制媒体类型、文件名和内容响应行为
- [x] 1.6 为应用能力和路由编写测试：空目录、文件列表/读取、下载、owner/Agent 隔离、失效 debug/published session、路径穿越与符号链接

## 2. 前端工作区体验

- [x] 2.1 添加 workspace API client、类型和鉴权内容读取/下载逻辑的单元测试
- [x] 2.2 在 Agent DebugPanel 增加当前 debug Session 文件列表、预览和下载，并在 session 建立及每轮终态后刷新
- [x] 2.3 在正式 ChatPage 增加当前 published Session 文件列表、预览和下载，并在每轮终态后刷新
- [x] 2.4 在会话管理正式 Session 详情增加 workspace 文件列表、预览和下载入口
- [x] 2.5 为 debug、正式对话、Session 详情补充空态、加载/错误态、切换会话隔离和响应式交互测试

## 3. 文档与验证

- [x] 3.1 更新 `docs/modules/execution/api.md`、`docs/modules/sessions/api.md` 与 workspace 设计文档，记录路由、响应、安全约束和生命周期
- [x] 3.2 运行后端导入检查、相关后端测试及非集成测试
- [x] 3.3 运行前端相关测试与项目检查，验证 debug、正式对话和会话详情文件预览/下载
- [x] 3.4 运行 OpenSpec 校验并确认实现与本变更 specs 一致
