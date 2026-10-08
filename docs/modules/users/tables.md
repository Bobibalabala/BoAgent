# 用户模块表结构

| 表名 | 用途 |
|------|------|
| `boagent_users` | 用户账号、登录凭据及角色状态 |

## `boagent_users`

| 字段 | 类型 | 约束 | 索引 | 说明 |
|------|------|------|------|------|
| `user_id` | VARCHAR(32) | PK, NOT NULL | 主键索引 `pk_boagent_users` | 用户 ID，由服务端使用 `new_id('user')` 生成 |
| `username` | VARCHAR(50) | NOT NULL, UNIQUE | 唯一索引 `uq_boagent_users_username` | 用户名，必填且唯一；用于登录 |
| `email` | VARCHAR(255) | NULL, UNIQUE | 唯一索引 `uq_boagent_users_email` | 可选邮箱；填写时唯一 |
| `password_hash` | VARCHAR(255) | NOT NULL | 无 | 密码哈希，不保存明文密码 |
| `nickname` | VARCHAR(100) | NOT NULL | 无 | 展示昵称；未提供时默认等于 `username` |
| `role` | VARCHAR(30) | NOT NULL, DEFAULT 'user' | 无 | 用户角色，由服务端分配；注册请求不得指定 |
| `status` | SMALLINT | NOT NULL, DEFAULT 1 | 无 | `0` 未启用，`1` 已启用；新注册用户默认启用 |
| `created_at` | BIGINT | NOT NULL | 无 | 创建时间，Unix 毫秒时间戳 |
| `updated_at` | BIGINT | NOT NULL | 无 | 更新时间，Unix 毫秒时间戳 |
| `deleted_at` | BIGINT | NULL | 无 | 软删除时间，Unix 毫秒时间戳；NULL 表示未删除 |

### 当前实现状态

当前用户表与 ORM、迁移和注册/登录流程一致。用户会话、refresh token、邮箱验证凭据和用户管理扩展不放入本表，当前仅使用 access JWT。


| 索引名 | 类型 | 字段 | 用途 |
|--------|------|------|------|
| `pk_boagent_users` | 主键索引 | `user_id` | 按用户 ID 获取当前用户及未来跨模块外键关联 |
| `uq_boagent_users_username` | 唯一索引 | `username` | 用户名登录、注册时保证唯一 |
| `uq_boagent_users_email` | 唯一索引 | `email` | 可选邮箱唯一性；本次不用于登录 |

主键和唯一约束会自动创建对应索引，不重复创建同字段的普通索引。`password_hash`、`nickname`、`role`、`status`、`created_at`、`updated_at`、`deleted_at` 不参与当前高频过滤或排序，不单独建立索引。管理列表尚未纳入本次范围，故不预建 role/status/deleted_at 复合索引。

### 约束与规则

- `username` 必填、唯一，作为用户名登录标识。
- `email` 可选；非空时必须唯一。注册时用户名和邮箱都应规范化（去首尾空格并转小写），由数据库唯一约束兜底并发冲突。
- `nickname` 可选输入，落库时不能为空；未提供时使用 `username`。昵称不要求唯一，也不作为登录凭证。
- `role` 由服务端分配，新注册默认 `user`。初始管理员通过受控流程创建；公开注册请求不能赋权。
- `status` 只允许 `0` 和 `1`；只有 `status = 1` 且未软删除的账号可以登录和通过当前用户鉴权。
- 软删除不物理删除记录；已删除用户不得登录或通过 JWT 当前用户校验。软删除后仍保留 username/email 唯一约束，不允许复用。
- 用户会话、refresh token、邮箱验证凭据不放入用户主表；本次仅实现 access JWT。

### 待确认

无。
