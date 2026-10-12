# user-auth Specification

## Purpose
TBD

## Requirements

### Requirement: Persist user accounts with unique login identifiers

系统 MUST 在 `users` 表持久化账号，使用 `user_id` 作为主键。`username` MUST 必填且唯一；`email` MAY 为空，非空时 MUST 唯一；`nickname` MAY 在注册请求中省略，保存时缺省为规范化后的 `username`。用户名和邮箱在持久化前 MUST 去除首尾空白并转小写。数据库 MUST 以主键和唯一约束保证唯一性，不能仅依赖应用层预查。记录 MUST 包含 password hash、由服务端管理的 role、整数 status、毫秒 `created_at` / `updated_at` 以及可空毫秒 `deleted_at`。密码 MUST 复用 core password hashing 能力，明文不得落库或写日志。软删除记录 MUST 保留 username/email 唯一性。

#### Scenario: Create account with username only
- **WHEN** 提交有效 username、密码且省略 email 和 nickname 的注册请求
- **THEN** 系统持久化规范化 username、哈希密码、NULL email，并将 nickname 设为 username

#### Scenario: Create account with optional email and nickname
- **WHEN** 提交有效 username、密码、email 和 nickname
- **THEN** 系统持久化规范化后的 username/email 及提供的 nickname

#### Scenario: Reject duplicate username under concurrent registration
- **WHEN** 两个并发注册请求使用同一个规范化 username
- **THEN** 最多一个账号创建成功，另一个请求收到稳定的冲突响应

#### Scenario: Reject duplicate non-null email
- **WHEN** 注册请求使用已被未删除账号占用的规范化 email
- **THEN** 系统不创建账号并返回冲突响应

#### Scenario: Preserve unique identifiers after soft deletion
- **WHEN** 某账号被软删除后再次使用其 username 或 email 注册
- **THEN** 系统拒绝重复标识，不释放唯一约束

#### Scenario: Do not persist or log plaintext password
- **WHEN** 用户注册且请求正常处理
- **THEN** 数据库仅保存密码哈希，日志不含明文密码或完整哈希

### Requirement: Assign role and status on the server

系统 MUST 在用户表保存 role 与整数 status。`status` MUST 只允许 `0`（未启用）和 `1`（启用）。新注册账号 MUST 由服务端设为 `status=1`、`role='user'`。注册请求 MUST NOT 设置或覆盖 `user_id`、`role`、`status`、`password_hash`。未启用或软删除账号 MUST NOT 登录或通过当前用户鉴权。role MUST NOT 被写入 JWT；任何角色保护 MUST 在服务端根据当前账号记录校验。

#### Scenario: Create new user with default role and enabled status
- **WHEN** 用户通过有效注册请求创建账号
- **THEN** 系统设置 role 为 `user`、status 为 `1`，注册响应不包含 access token

#### Scenario: Reject login for disabled account
- **WHEN** username 和密码正确但账号 status 为 0
- **THEN** 系统拒绝登录且不签发 JWT

#### Scenario: Reject login for soft-deleted account
- **WHEN** username 和密码正确但账号 deleted_at 非空
- **THEN** 系统拒绝登录且不签发 JWT

#### Scenario: Stop access after account is disabled
- **WHEN** 用户已有未过期 JWT，但其账号被禁用
- **THEN** 后续受保护请求被拒绝

#### Scenario: Keep role out of access token
- **WHEN** 用户成功登录并获得 JWT
- **THEN** token payload 仅使用现有 core JWT 契约，不包含 role 或其他业务授权字段

### Requirement: Register and authenticate with username and password

系统 MUST 提供无需已有 JWT 的注册和登录 HTTP 路由。注册 MUST 验证输入、哈希密码并创建账号；`nickname` 省略时使用 username，新账号默认 `role='user'`、`status=1`。注册 MUST 返回用户公开资料但不得自动签发 JWT。登录 MUST 以 username 和密码核验凭据，错误凭据不得泄漏账号是否存在。登录仅对 status 为 1 且未软删除的账号成功，并 MUST 返回由 `core/security/jwt.py` 签发的 access token 和不含敏感字段的用户资料。注册、登录和用户查询 MUST 使用项目统一 HTTP 响应信封与错误映射。

#### Scenario: Register with valid username and password
- **WHEN** 未认证客户端提交有效 username、密码以及可选 email/nickname
- **THEN** 系统创建用户并返回公开用户资料，不返回 password_hash

#### Scenario: Login successfully with enabled account
- **WHEN** 用户以正确 username/password 登录且账号已启用、未软删除
- **THEN** 系统返回有效 JWT access token、token_type bearer 和公开用户资料

#### Scenario: Reject invalid credentials without account enumeration
- **WHEN** 客户端提交不存在的用户名或错误密码
- **THEN** 两种情况均返回相同认证失败语义，且不签发 token

#### Scenario: Reject duplicate registration
- **WHEN** 注册请求中的 username 或非空 email 已被占用
- **THEN** 系统返回冲突响应且不返回内部数据库错误

#### Scenario: Reject password beyond hashing limit
- **WHEN** 注册或登录请求的密码超过 72 字节
- **THEN** 系统在输入校验阶段返回统一校验失败响应，不进入哈希流程

#### Scenario: Login routes do not require authentication
- **WHEN** 未携带 JWT 的客户端调用注册或登录路由
- **THEN** 请求可进入业务校验流程而不因缺少 JWT 被拒绝

### Requirement: Resolve and authorize the current user from JWT

系统 MUST 提供 core HTTP Depends，从 Bearer Authorization header 提取 access token，并调用 `core/security/jwt.py` 校验签名与过期时间取得 `user_id`。缺失、格式错误、签名无效或过期 token MUST 映射为统一 401（`40100`）；已认证但账号禁用或软删除 MUST 映射为统一 403（`40300`）；用户不存在按未认证映射为 401。受保护业务请求 MUST 验证对应用户存在、未软删除且 status 为 1。用户模块 MUST 提供可复用的服务端 role guard，按当前数据库中的 role 校验显式声明的允许角色；不得仅依赖客户端界面隐藏。当前用户 API MUST 返回 `user_id`、username、email、nickname、role 和 status 等公开字段，不暴露 password_hash。core HTTP 层 MUST NOT import 用户 ORM 或业务模块；业务用户查询由用户模块/application 完成。

#### Scenario: Resolve current user from valid bearer token
- **WHEN** 客户端携带有效 access JWT 调用受保护的当前用户路由
- **THEN** 系统从 token 取得 user_id，确认账号有效并返回公开资料

#### Scenario: Reject missing bearer token
- **WHEN** 客户端未携带 Authorization Bearer token 调用受保护路由
- **THEN** 系统返回统一 401 错误信封

#### Scenario: Reject invalid or expired bearer token
- **WHEN** 客户端携带签名无效、格式错误或已过期的 token
- **THEN** 系统返回统一 401 错误信封

#### Scenario: Reject token for unavailable user
- **WHEN** token 有效但用户不存在、已禁用或已软删除
- **THEN** 用户不存在映射为统一 401，已禁用或已软删除映射为统一 403，且不返回用户资料

#### Scenario: Return role without exposing credentials
- **WHEN** 已认证用户读取当前用户资料
- **THEN** 响应包含当前服务端 role，但不包含 password_hash、密码或 token secret

### Requirement: Document and test the user account contract

用户模块 MUST 在 `docs/modules/users/tables.md` 与 `docs/modules/users/api.md` 记录实际实现的表结构、约束、索引、API 路径、请求和响应。测试 MUST 覆盖用户持久化及唯一约束、注册和登录成功/失败、禁用与软删除账号拒绝、JWT 缺失/无效/过期处理，并覆盖异步数据库路径。索引 MUST 匹配实际查询：user_id 主键索引、username/email 唯一索引；只有实现角色/状态/删除状态筛选列表时才建立相应复合索引。实现与文档、迁移及测试 MUST 保持一致。

#### Scenario: Verify schema and API documents match implementation
- **WHEN** 用户模块及迁移实现完成
- **THEN** 表文档、API 文档准确描述列、索引、状态值和实际路由契约

#### Scenario: Run authentication behavior tests
- **WHEN** 执行用户模块和 core HTTP 测试
- **THEN** 规格中的主要成功、冲突、认证失败和不可用账号场景均有自动化断言
