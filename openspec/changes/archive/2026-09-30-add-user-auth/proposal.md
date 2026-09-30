## Why

BoAgent 当前已有密码哈希、JWT 和数据库基础设施，但没有用户账号、注册、登录或当前用户鉴权入口，业务 API 无法建立可信的用户身份，也无法根据角色和账号状态执行授权。现在补齐最小本地认证闭环，为后续 Agent、会话和管理面提供稳定的 `user_id` 归属与访问控制基础。

## What Changes

- 新增用户业务模块，持有用户账号表、ORM、仓储和账号状态查询能力。
- 新增用户名密码注册接口：`username` 必填且唯一，`email` 可选且唯一，`nickname` 可选且默认等于 `username`。
- 新增用户名密码登录，登录成功后签发现有 core JWT access token；新注册用户默认启用、默认 `role=user`，注册成功不自动登录。
- 新增当前用户接口，并在 JWT 解析后检查用户存在、未软删除且 `status = 1`。
- 用户表使用 `user_id` 作为主键，增加 `role`、`status`、密码哈希、可选邮箱和软删除字段，并定义主键、username/email 唯一索引；不为尚不存在的管理列表预建索引。
- 将用户注册、登录、当前用户 API 和表结构写入模块设计文档与 OpenSpec 测试规范。
- 将认证路由接入应用；注册、登录不要求已有 JWT，受保护接口使用全站 HTTP Depends。

## Capabilities

### New Capabilities

- `user-auth`: 用户账号、注册、登录、JWT 身份解析、当前用户鉴权和基础角色信息。

### Modified Capabilities

<!-- 本次不改变已有 core security、database 或 HTTP 能力的规范；业务模块复用其既有契约。 -->

## Impact

- 代码：`backend/boagent/modules/users/`、`backend/boagent/core/http/deps.py`、`backend/boagent/main.py`。
- 数据库：新增 `users` 表及 Alembic 迁移；其他现有业务表后续通过 `user_id` 关联，不在本变更中改造。
- 文档：`docs/modules/users/tables.md`、`docs/modules/users/api.md`，以及本变更的用户认证规格。
- 测试：用户仓储、注册、登录、重复标识、账号状态、JWT 当前用户依赖和路由访问控制测试。
- 复用依赖：`core/security/password.py`、`core/security/jwt.py`、`core/http/responses.py`、`core/http/exceptions.py`、`core/infra/database`。
- 不包含邮箱验证、OAuth、刷新令牌、登出撤销、密码找回或完整用户管理后台；这些需要独立的会话、外部身份或邮件设计。