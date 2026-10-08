# 用户模块 API

前缀：`/api/v1/users`。认证端点属于账号业务，第一版由用户模块提供；注册和登录路由不要求已有 JWT。统一响应包装见 `docs/stack.md`。

## 当前实现状态

当前已实现注册、用户名登录、当前用户查询和 JWT 鉴权。用户管理、刷新令牌、登出撤销、OAuth 和邮箱验证不在当前范围内。


| 方法 | 路径 | 认证 | 说明 |
|------|------|------|------|
| POST | `/register` | 否 | 使用用户名和密码注册；邮箱、昵称可选；新账号默认启用且 role 为 user，不自动登录 |
| POST | `/login` | 否 | 使用用户名和密码登录，成功后签发访问 JWT |
| GET | `/me` | 是 | 返回当前登录用户的安全资料和角色 |

角色管理、用户列表、资料修改、邮箱验证、OAuth、刷新令牌及登出撤销不纳入当前 API 草案，需在范围确定后补充。

## 请求体

### `POST /register`

```json
{
  "username": "alice",
  "password": "at-least-eight-characters",
  "email": "alice@example.com",
  "nickname": "Alice"
}
```

`email`、`nickname` 可以省略或为 `null`。未提供 `nickname` 时，服务端使用规范化后的 `username`。注册请求不得包含 `user_id`、`role`、`status` 或 `password_hash`。

`password` 必填，且不得超过 72 字节（bcrypt 的处理上限）；超限在 schema 层拒绝为 `42200`，不进入业务层。

### `POST /login`

```json
{
  "username": "alice",
  "password": "at-least-eight-characters"
}
```

第一版仅支持用户名登录；email 仅保存，不作为登录标识。

## 响应体

### 注册成功

`data` 返回用户公开资料，不返回密码或哈希：

```json
{
  "user": {
    "user_id": "user.0123456789abcdef",
    "username": "alice",
    "email": "alice@example.com",
    "nickname": "Alice",
    "role": "user",
    "status": 1,
    "created_at": 1780000000000,
    "updated_at": 1780000000000
  }
}
```

### 登录成功

```json
{
  "access_token": "<JWT>",
  "token_type": "bearer",
  "user": {
    "user_id": "user.0123456789abcdef",
    "username": "alice",
    "email": "alice@example.com",
    "nickname": "Alice",
    "role": "user",
    "status": 1
  }
}
```

`access_token` 的签发与过期规则复用 `core/security/jwt.py` 的现有配置。

### `GET /me` 成功

```json
{
  "user_id": "user.0123456789abcdef",
  "username": "alice",
  "email": "alice@example.com",
  "nickname": "Alice",
  "role": "user",
  "status": 1
}
```

## 失败场景

- 用户名已存在：冲突响应。
- 邮箱已被其他账号使用：冲突响应。
- 密码超过 72 字节：`42200` 校验失败。
- 用户名或密码错误：统一返回认证失败，不泄漏账号是否存在。
- 账号 `status = 0`、已软删除或不存在：拒绝登录；已有 JWT 请求也不得通过当前用户校验。
- 缺失、无效或过期 JWT：`GET /me` 返回未认证响应。
- 未知 `role` 或请求体试图指定 `role` / `status`：拒绝非法输入；权限字段由服务端控制。

## 决策边界

- 新注册账号默认 `status=1`、`role='user'`，可以随后使用 username 登录。
- 初始管理员通过受控的运维流程创建，不提供公开角色赋权 API。
- 可在仓库根目录运行 `backend/.venv/bin/python scripts/create_user.py --admin` 创建管理员；命令会交互式隐藏读取并确认密码，密码不得作为命令行参数传入。
- 不带 `--admin` 时，该命令创建普通用户；可用 `--username`、`--email` 和 `--nickname` 预填非敏感字段。执行前必须完成数据库迁移并确认 `.env` 指向目标数据库。
- 邮箱可选保存但本版本不验证、不用于登录。
- 注册不自动登录；注册成功仅返回公开用户资料。
