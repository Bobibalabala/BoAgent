## 1. Backend Session List API

- [x] 1.1 扩展 Session 列表仓储和应用服务：支持 `created_from` / `created_to` 包含式毫秒时间过滤，保留 owner scope 与 Agent 筛选，默认每页 20 条并按 `updated_at DESC` 排序；通过 `PublicAgentsCapability` 批量组合 Agent 名称，并批量统计每个会话的 Turn 数。
- [x] 1.2 在 sessions 路由接入并校验新筛选参数；对起止逆序返回稳定客户端错误；保持既有分页响应格式和旧客户端兼容。
- [x] 1.3 为列表筛选、组合条件、默认分页/排序、Agent 名称 capability、Turn 聚合、空结果和跨用户隔离补充后端测试。
- [x] 1.4 更新 `docs/modules/sessions/api.md`，记录新增 query 参数、默认值、筛选语义、排序和响应字段。

## 2. Frontend Session Management

- [x] 2.1 新增 `features/sessions/` 类型、API service 与服务测试，对接分页会话列表和分页会话详情。
- [x] 2.2 新增受保护的 `/sessions` 路由与侧栏“会话管理”入口，并为侧栏入口补充测试；遵循现有工作台布局与前端规范。
- [x] 2.3 实现会话列表：默认跨 Agent 最近 20 条、分页、Agent 筛选、创建日期范围筛选、组合筛选、重置、加载/错误/空状态，并保留列表状态。
- [x] 2.4 实现列表选择后的同页只读详情：完整分页加载 Turns，按轮次显示 query、answer、工具调用、执行状态和安全错误信息；不提供发送、继续、停止或删除操作。
- [x] 2.5 为会话管理页面编写组件测试，覆盖初始列表、筛选与分页、同页选择、长会话多页加载、失败状态、工具详情及无写操作控制。
- [x] 2.6 为侧栏会话管理入口补充导航测试。

## 3. Verification and Documentation

- [x] 3.1 按项目要求运行后端导入检查与非集成测试，并修复本变更导致的失败。
- [x] 3.2 运行前端相关测试及生产构建，确认路由、API 类型和页面布局通过。
- [x] 3.3 核对变更 spec、会话模块 API 文档与实现一致；不修改 OpenSpec 基线 spec。
