## 1. 扩展时间工具

- [x] 1.1 在 `boagent/core/common/clock.py` 添加 `now()` 函数，返回当前 UTC datetime 对象
- [x] 1.2 在 `boagent/core/common/clock.py` 添加 `now_s()` 函数，返回 Unix 秒时间戳

## 2. 实现密码哈希模块

- [x] 2.1 实现 `boagent/core/security/password.py` 的 `hash_password()` 函数
- [x] 2.2 实现 `boagent/core/security/password.py` 的 `verify_password()` 函数
- [x] 2.3 添加输入校验（空值、72 字节限制）和异常处理

## 3. 实现 JWT 令牌模块

- [x] 3.1 实现 `boagent/core/security/jwt.py` 的 `create_access_token()` 函数
- [x] 3.2 实现 `boagent/core/security/jwt.py` 的 `parse_access_token()` 函数
- [x] 3.3 添加输入校验（空值）和异常处理
- [x] 3.4 从 `clock.py` 导入 `now()` 和 `now_s()` 用于时间戳生成

## 4. 实现字段加密模块

- [x] 4.1 实现 `boagent/core/security/crypto.py` 的 `encrypt()` 函数
- [x] 4.2 实现 `boagent/core/security/crypto.py` 的 `decrypt()` 函数
- [x] 4.3 实现 `boagent/core/security/crypto.py` 的 `generate_crypto_key()` 函数
- [x] 4.4 实现 `boagent/core/security/crypto.py` 的 `validate_crypto_key()` 函数
- [x] 4.5 添加输入校验（空值）和异常处理

## 5. 更新文档

- [x] 5.1 更新 `boagent/core/security/security.md`，补充实现细节、异常处理策略和使用示例
- [x] 5.2 在 `security.md` 中添加 `clock.py` 新增函数的说明

## 6. 验证集成

- [x] 6.1 运行 `python3 scripts/check_imports.py` 检查导入路径正确性（脚本不存在，改为手动导入测试）
- [x] 6.2 确认 `pyproject.toml` 包含依赖：`bcrypt`、`pyjwt`、`cryptography`
- [x] 6.3 在 Python REPL 中手动测试三个模块的基本功能
