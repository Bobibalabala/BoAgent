## Why

BoAgent 已具备用户名密码注册、登录和当前用户 API，但前端仍停留在基础欢迎页，用户无法通过界面创建账号或登录进入平台。补齐前端认证入口，使现有 API 可被实际使用，并为后续受保护页面提供统一的登录态边界。

## What Changes

- 新增独立的认证布局，以及登录、注册页面和对应路由；认证页面不显示工作台侧边栏。
- 登录页调用现有 `POST /api/v1/users/login`，解析统一响应信封，显示校验、认证失败和网络错误；登录成功后持久化 access token 并进入原目标页或工作台首页。
- 注册页调用现有 `POST /api/v1/users/register`，收集用户名、密码及可选邮箱/昵称；注册成功后引导用户返回登录页，不自动视为已登录。
- 提供共享认证状态与受保护路由行为；受保护请求携带 Bearer token，`GET /api/v1/users/me` 用于恢复会话，认证失效时清除本地会话并引导重新登录。
- 为登录、注册、错误处理、会话恢复和路由跳转补充前端测试规范及测试。

## Capabilities

### New Capabilities
- `frontend-user-auth`: 前端登录、注册、会话持久化、受保护路由及认证错误处理。

### Modified Capabilities

无。

## Impact

- 影响 `frontend/apps/web/src` 的路由、页面、布局、API 请求工具和认证状态管理。
- 使用现有后端接口 `POST /api/v1/users/login`、`POST /api/v1/users/register`、`GET /api/v1/users/me`，不新增后端 API。
- 遵循现有 React、TypeScript、React Router、Tailwind v4、shadcn 风格组件和 Lucide 图标约定；按需要补齐前端测试工具配置。
