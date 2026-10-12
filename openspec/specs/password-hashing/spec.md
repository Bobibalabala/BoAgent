# password-hashing Specification

## Purpose
TBD

## Requirements

### Requirement: Hash password with bcrypt
系统必须使用 bcrypt 算法对明文密码进行哈希，生成包含盐的哈希字符串。

#### Scenario: 成功哈希密码
- **WHEN** 调用 `hash_password("mypassword123")`
- **THEN** 返回有效的 bcrypt 哈希字符串（以 `$2b$` 开头）

#### Scenario: 拒绝空密码
- **WHEN** 调用 `hash_password("")`
- **THEN** 抛出 `ValueError` 异常，消息为 "Password cannot be empty"

#### Scenario: 拒绝超长密码
- **WHEN** 调用 `hash_password()` 传入超过 72 字节的密码
- **THEN** 抛出 `ValueError` 异常，消息为 "Password too long (max 72 bytes)"

### Requirement: Verify password against hash
系统必须核对明文密码与 bcrypt 哈希是否匹配，返回布尔值。

#### Scenario: 密码匹配
- **WHEN** 调用 `verify_password("mypassword123", valid_hash)` 且密码正确
- **THEN** 返回 `True`

#### Scenario: 密码不匹配
- **WHEN** 调用 `verify_password("wrongpassword", valid_hash)` 且密码错误
- **THEN** 返回 `False`

#### Scenario: 哈希格式无效
- **WHEN** 调用 `verify_password("test", "invalid-hash-format")`
- **THEN** 抛出 `ValueError` 异常，消息包含 "Invalid bcrypt hash format"

#### Scenario: 空输入拒绝
- **WHEN** 调用 `verify_password("", hash)` 或 `verify_password(password, "")`
- **THEN** 抛出 `ValueError` 异常

### Requirement: Use default cost factor
系统必须使用 bcrypt 库的默认成本因子（当前为 12），不允许调用方按请求修改。

#### Scenario: 成本因子一致性
- **WHEN** 多次调用 `hash_password()` 哈希同一密码
- **THEN** 所有哈希字符串的成本因子部分相同（`$2b$12$`）

### Requirement: No logging of sensitive data
系统不得将明文密码或哈希值记录到日志。

#### Scenario: 哈希操作不产生敏感日志
- **WHEN** 调用 `hash_password()` 或 `verify_password()`
- **THEN** 日志中不包含明文密码或完整哈希值
