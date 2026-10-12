# jwt-token Specification

## Purpose
TBD

## Requirements

### Requirement: Create JWT access token
系统必须生成 HS256 算法的 JWT 访问令牌，包含 `sub`（user_id）、`iat`（签发时间）、`exp`（过期时间）声明。

#### Scenario: 成功创建令牌
- **WHEN** 调用 `create_access_token("usr.abc123")`
- **THEN** 返回有效的 JWT 字符串，解码后包含 `sub`、`iat`、`exp` 字段

#### Scenario: 过期时间正确设置
- **WHEN** 调用 `create_access_token(user_id)` 且 `settings.jwt_expire_minutes=60`
- **THEN** 返回的 JWT 的 `exp` 字段为当前时间 + 60 分钟（Unix 秒时间戳）

#### Scenario: 拒绝空 user_id
- **WHEN** 调用 `create_access_token("")`
- **THEN** 抛出 `ValueError` 异常，消息为 "user_id cannot be empty"

### Requirement: Parse and validate JWT
系统必须校验 JWT 的签名和过期时间，成功则返回 `user_id`，失败则抛出异常。

#### Scenario: 成功解析有效令牌
- **WHEN** 调用 `parse_access_token(valid_token)`
- **THEN** 返回令牌中的 `sub` 值（user_id）

#### Scenario: 令牌已过期
- **WHEN** 调用 `parse_access_token(expired_token)`
- **THEN** 抛出 `jwt.ExpiredSignatureError` 异常

#### Scenario: 签名无效
- **WHEN** 调用 `parse_access_token(tampered_token)` 且签名被篡改
- **THEN** 抛出 `jwt.InvalidTokenError` 异常

#### Scenario: 令牌格式错误
- **WHEN** 调用 `parse_access_token("not.a.jwt")`
- **THEN** 抛出 `jwt.InvalidTokenError` 异常

#### Scenario: 缺少 sub 声明
- **WHEN** 调用 `parse_access_token()` 传入没有 `sub` 字段的有效 JWT
- **THEN** 抛出 `jwt.InvalidTokenError` 异常，消息包含 "Missing 'sub' claim"

#### Scenario: 拒绝空令牌
- **WHEN** 调用 `parse_access_token("")`
- **THEN** 抛出 `ValueError` 异常，消息为 "Token cannot be empty"

### Requirement: Use minimal payload
系统必须仅在 JWT 载荷中包含 `sub`、`iat`、`exp` 三个声明，不包含权限、角色或其他业务信息。

#### Scenario: 载荷结构最小化
- **WHEN** 调用 `create_access_token(user_id)` 创建令牌
- **THEN** 解码后的载荷只包含 `sub`、`iat`、`exp` 三个键

### Requirement: Mandatory expiration
系统必须为所有 JWT 设置过期时间，不允许创建永不过期的令牌。

#### Scenario: 令牌必须包含过期时间
- **WHEN** 调用 `create_access_token(user_id)`
- **THEN** 返回的 JWT 必须包含 `exp` 声明且值为未来时间戳

### Requirement: Use HS256 algorithm
系统必须使用 HS256（HMAC-SHA256）算法签名和校验 JWT。

#### Scenario: 算法一致性
- **WHEN** 调用 `create_access_token()` 创建令牌
- **THEN** JWT 头部的 `alg` 字段为 "HS256"

#### Scenario: 拒绝其他算法
- **WHEN** 使用其他算法（如 RS256）签名的 JWT 调用 `parse_access_token()`
- **THEN** 抛出 `jwt.InvalidTokenError` 异常
