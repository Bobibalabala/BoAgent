## Why

当前 Agent 管理后端已经提供编辑态 Agent 的列表、创建、编辑、复制、归档和软删除能力，但前端尚未提供对应的管理界面。用户无法通过现有 Web 应用发现 Agent、编辑模型与提示词配置，也无法管理工具、MCP 和 Skill 绑定。现在补齐前端管理 UI，可以让 Agent 编辑态能力形成可用的端到端产品闭环，并沿用现有模型管理、认证、主题和布局体系。

## What Changes

- 新增 Agent 列表页，支持名称/描述搜索、分页、状态展示和默认名称排序。
- 新增 Agent 创建页和编辑页，以分区配置工作台呈现基本信息、模型、系统提示词、Agent 参数及工具/MCP/Skill 绑定。
- 接入现有 Agent 管理 API，实现创建、详情加载、更新、复制、归档和软删除。
- 增加保存中、未保存变更、空状态、加载失败、权限错误和操作确认等交互状态。
- 沿用现有应用布局、主题变量、Radix UI 和 Lucide 图标，并适配桌面、平板和移动端。
- 增加前端类型、服务、状态管理、组件测试和页面测试。
- 本次不新增发布、运行、会话、分享、归档恢复或执行记录 UI。

## Capabilities

### New Capabilities

- `agent-management-ui`: Agent 编辑态管理的 Web 页面、配置表单、资源选择和操作交互。

### Modified Capabilities

- `agent-management`: 补充已有 Agent 管理能力的前端消费约束，包括列表参数、编辑状态反馈和操作结果展示。

## Impact

- 影响 `frontend/apps/web/src/pages`、`frontend/apps/web/src/features`、共享 API/认证和应用路由。
- 复用现有后端 `/api/v1/agents/` 接口及模型、工具、MCP、Skill 资源接口；若资源接口尚未可用，选择器需要提供空状态和可替换的数据服务边界。
- 可能更新 Agent 模块 API 文档和前端相关规格。
- 不修改 Agent 数据表和后端事务边界，不引入新的前端依赖。
