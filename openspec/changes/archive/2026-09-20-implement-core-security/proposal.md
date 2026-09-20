## Why

BoAgent 需要基础的安全能力来支持用户认证、敏感数据保护和会话管理。目前 `core/security` 目录只有设计文档和空文件，三个核心模块（密码哈希、JWT、字段加密）尚未实现，阻碍了用户认证等业务模块的开发。

## What Changes

- 实现 `password.py`：提供 bcrypt 密码哈希和核对功能
- 实现 `jwt.py`：提供 JWT 访问令牌的签发和校验功能  
- 实现 `crypto.py`：提供 Fernet 敏感字段加解密功能，包含密钥校验和生成工具
- 扩展 `common/clock.py`：添加 `now()` 和 `now_s()` 工具函数以支持 JWT 时间戳
- 更新 `security.md`：同步最新的实现细节、异常处理策略和使用示例

## Capabilities

### New Capabilities
- `password-hashing`: 密码哈希与核对，基于 bcrypt
- `jwt-token`: JWT 访问令牌的签发与校验，基于 HS256
- `field-encryption`: 敏感字段的可逆加解密，基于 Fernet
- `time-utilities`: UTC 时间工具扩展（datetime 对象和秒级时间戳）

### Modified Capabilities
<!-- 无现有能力变更 -->

## Impact

- **新增依赖**：`bcrypt`、`pyjwt`、`cryptography`（需在 `pyproject.toml` 确认）
- **配置依赖**：`settings.jwt_secret`、`settings.jwt_expire_minutes`、`settings.crypto_key`
- **影响模块**：
  - `core/security/`：三个文件从空实现变为完整功能
  - `core/common/clock.py`：添加两个新函数
  - 未来的 `auth` 模块将依赖这些能力
  - `core/http/deps.py` 未来将调用 `parse_access_token` 进行鉴权
