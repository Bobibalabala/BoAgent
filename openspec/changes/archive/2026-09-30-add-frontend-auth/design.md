## Context

BoAgent 的前端位于 `frontend/apps/web`，采用 React 18、TypeScript、Vite、React Router 6、Tailwind CSS v4 和本地 shadcn 风格组件。当前只有工作台布局和欢迎页，`shared/utils/api.ts` 使用原生 `fetch`，尚未处理后端统一响应信封，也没有认证状态、登录/注册页面或路由守卫。

后端用户模块已经稳定提供三个接口：

- `POST /api/v1/users/login`：接受 `username` 和 `password`，成功返回 `data.access_token`、`token_type` 和公开用户资料。
- `POST /api/v1/users/register`：接受 `username`、`password` 及可选 `email`、`nickname`，成功只返回公开用户资料，不自动登录。
- `GET /api/v1/users/me`：要求 `Authorization: Bearer <access_token>`，返回当前用户公开资料。

所有接口使用 `{ code, message, request_id, data, timestamp }` 信封。前端必须遵守后端既有 API，不在本变更中增加后端接口。项目规则要求表单使用受控组件、请求通过 service、全局认证状态使用 Zustand；当前依赖中尚未包含 Zustand 或前端测试运行器，需要在实现阶段根据实际测试方案补齐精确版本依赖。

## Goals / Non-Goals

**Goals:**

- 提供不带工作台 Header/Sidebar 的独立认证布局。
- 提供用户名密码登录和注册页面，并与既有用户 API 完整对接。
- 统一解析 HTTP 状态、业务 `code` 和后端错误信封，向表单呈现可操作的错误反馈。
- 将 access token 持久化到浏览器存储，支持刷新页面后恢复当前用户。
- 登录成功后支持返回原目标路径；没有目标路径时进入 `/`。
- 注册成功后明确提示账号已创建，并引导用户到登录页，不自动伪造登录状态。
- 对需要登录的页面提供路由保护；token 缺失、无效或 `/me` 返回未认证时清理会话并回到 `/login`。
- 为 API service、认证状态转换、表单关键交互和路由行为提供自动化测试。

**Non-Goals:**

- 不新增或修改后端 API。
- 不实现 refresh token、服务端登出撤销、密码找回、邮箱验证、OAuth 或邮箱登录。
- 不实现角色管理、用户管理后台或细粒度权限页面。
- 不把敏感凭据写入日志，不在前端保存密码。
- 不在本次重做现有工作台的业务页面和视觉主题。

## Decisions

### D1: 认证页面使用独立布局

登录和注册路由使用 `AuthLayout`，只保留品牌、主题切换和表单内容；现有 `AppLayout` 继续用于已认证工作台。这样可以避免未登录用户看到空的业务侧边栏，也让认证流程在移动端拥有独立的响应式结构。

备选方案是让所有路由共享 `AppLayout` 并在页面内隐藏部分元素；该方案会将认证条件扩散到布局组件，且容易产生空白导航区域，因此不采用。

### D2: 认证状态集中到 service 与 Zustand store

创建类型明确的 users/auth service，负责构造登录、注册和 `/me` 请求；创建认证 store 负责 `accessToken`、`user`、初始化状态、登录成功、会话恢复和登出。token 使用固定的 `localStorage` key 持久化，store 初始化时先读取 token，再异步调用 `/users/me` 验证账号当前仍可用。

备选方案是只在 `LoginPage` 内使用 `useState` 和直接 `fetch`；这种方式无法可靠地支持页面刷新、路由守卫和其它页面复用，故不采用。

### D3: API 层统一解包后端响应信封

扩展现有请求工具，使请求支持 JSON body、Bearer header 和统一的错误对象。请求层先检查 HTTP 状态，再检查 envelope `code`；成功返回 `data`，失败抛出包含 HTTP status、业务 code 和 message 的可辨识错误。认证 service 不直接依赖页面组件解析原始 JSON。

后端错误消息可能是英文协议消息，页面层使用业务 code 映射稳定的中文用户提示，未知错误使用通用提示，避免把内部实现细节直接暴露给用户。

### D4: 用 location state 传递登录后目标路径

受保护路由发现未认证时，使用 React Router 的 `Navigate` 将当前 pathname/search 写入 `location.state.from` 并跳转 `/login`。登录成功后仅在同源、有效的内部路由范围内恢复该目标；没有目标或目标不可用时跳转 `/`。不接受 URL 中的外部重定向地址。

备选方案是使用全局变量或只固定跳首页；全局变量在刷新后丢失，固定首页会破坏用户原本的操作路径，因此采用路由 state 加安全回退。

### D5: 注册与登录职责保持分离

注册成功只代表账号已创建，页面清理密码字段、展示成功状态并导航到 `/login`，可通过 location state 带入规范化用户名作为登录提示。注册接口不返回 token 的事实在前端保留，不通过假设自动登录来改变后端契约。

### D6: 受保护请求在失效时清理会话

认证请求统一读取 store 中的 token 并发送 `Authorization: Bearer ...`。`/me` 返回 401、解析失败或 token 为空时，store 清除 token 和用户；路由层回到登录页。403 作为账号当前不可用/无权限处理，不能静默当作有效登录。

## Risks / Trade-offs

- [Risk] `localStorage` 中的 token 会暴露给同源 JavaScript，在存在 XSS 时可能被读取。→ [Mitigation] 不保存密码、不打印 token，沿用现有后端 Bearer 契约；后续若后端支持 HttpOnly cookie，再单独设计 cookie 会话迁移。
- [Risk] 首次恢复会话期间页面可能短暂显示错误路由。→ [Mitigation] store 提供初始化状态，路由守卫在初始化完成前显示稳定的加载状态，不提前渲染受保护内容。
- [Risk] 后端错误 message 或 envelope 形状变化会导致页面提示不一致。→ [Mitigation] API 层集中校验 envelope，按稳定 HTTP status/业务 code 映射用户提示，并对未知形状使用通用错误。
- [Risk] 注册成功后用户可能误以为已经登录。→ [Mitigation] 明确展示“注册成功，请登录”，不写入 access token，并将用户名带入登录表单作为便利提示。
- [Risk] 新增 Zustand 和测试依赖造成锁文件变更。→ [Mitigation] 使用仓库规定的 pnpm，在实现前确认现有 workspace 依赖，固定精确版本并运行构建及非集成前端测试。
- [Risk] 受保护路由与当前占位首页的边界不清。→ [Mitigation] 将认证守卫做成可组合的 `ProtectedRoute`，只包裹明确需要登录的工作台路由；认证路由始终公开。

## Migration Plan

1. 在前端 workspace 中补齐认证所需依赖和测试配置，保持精确版本并更新锁文件。
2. 先实现类型、API service 和认证 store，再接入路由与页面，避免页面自行解析后端响应。
3. 将现有首页作为受保护工作台入口，加入登录/注册公开路由和认证布局。
4. 运行 TypeScript 构建、前端测试，并手动验证暗色/亮色主题、移动端布局、登录成功、注册成功和无效 token 流程。
5. 回滚时移除认证路由和页面，并恢复原首页路由；不涉及后端数据迁移。已创建的用户账号不因前端回滚删除。

## Open Questions

- 当前没有待解决的产品问题；本设计默认 token 使用 `localStorage`，登录成功默认进入 `/`，注册成功返回 `/login`。
- 前端测试运行器和 Zustand 是否已在 workspace 其它应用中存在，需实现时先检查并复用，避免重复依赖。
