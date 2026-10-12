# field-encryption Specification

## Purpose
TBD

## Requirements

### Requirement: Encrypt plaintext with Fernet
系统必须使用 Fernet（AES-128-CBC + HMAC）算法加密字符串，返回 URL-safe base64 编码的密文。

#### Scenario: 成功加密字符串
- **WHEN** 调用 `encrypt("sk-1234567890abcdef")`
- **THEN** 返回 Fernet 格式的密文字符串（以 `gAAAAA` 开头）

#### Scenario: 拒绝空明文
- **WHEN** 调用 `encrypt("")`
- **THEN** 抛出 `ValueError` 异常，消息为 "Plain text cannot be empty"

### Requirement: Decrypt Fernet ciphertext
系统必须解密 Fernet 密文，返回原始明文字符串。

#### Scenario: 成功解密
- **WHEN** 调用 `decrypt(ciphertext)` 且密文由 `encrypt()` 生成
- **THEN** 返回原始明文字符串

#### Scenario: 密文被篡改
- **WHEN** 调用 `decrypt(tampered_ciphertext)` 且密文被修改
- **THEN** 抛出 `InvalidToken` 异常

#### Scenario: 密钥错误
- **WHEN** 调用 `decrypt(ciphertext)` 但使用了不同的 `crypto_key`
- **THEN** 抛出 `InvalidToken` 异常

#### Scenario: 拒绝空密文
- **WHEN** 调用 `decrypt("")`
- **THEN** 抛出 `ValueError` 异常，消息为 "Ciphertext cannot be empty"

### Requirement: Generate crypto key
系统必须提供生成新 Fernet 密钥的工具函数，用于初始化或密钥轮换。

#### Scenario: 生成有效密钥
- **WHEN** 调用 `generate_crypto_key()`
- **THEN** 返回 44 字符的 URL-safe base64 字符串

#### Scenario: 生成的密钥可用
- **WHEN** 使用 `generate_crypto_key()` 生成的密钥设置 `settings.crypto_key`
- **THEN** `encrypt()` 和 `decrypt()` 可以正常工作

### Requirement: Validate crypto key format
系统必须在启动时校验 `crypto_key` 格式是否合法，格式错误时立即崩溃。

#### Scenario: 合法密钥通过校验
- **WHEN** 调用 `validate_crypto_key(valid_key)`
- **THEN** 不抛出异常

#### Scenario: 非法密钥拒绝
- **WHEN** 调用 `validate_crypto_key("invalid-key")`
- **THEN** 抛出 `ValueError` 异常，消息包含 "Invalid crypto_key format"

### Requirement: No TTL enforcement
系统不得对加密数据强制时效性检查，加密的数据只要密钥未轮换就一直有效。

#### Scenario: 解密不受时间限制
- **WHEN** 解密一个很久之前加密的密文
- **THEN** 成功返回明文，不抛出过期异常

### Requirement: Use process-level single key
系统必须使用 `settings.crypto_key` 作为唯一加密密钥，不支持多密钥并存。

#### Scenario: 使用配置中的密钥
- **WHEN** 调用 `encrypt()` 或 `decrypt()`
- **THEN** 使用 `settings.crypto_key` 作为 Fernet 密钥
