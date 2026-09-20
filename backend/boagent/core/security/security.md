# core/security

密码、令牌、字段加密。只提供算法，**不管这条路由能不能进、这个用户是不是管理员**。准入在 `core/http/deps.py` 和各模块 `presentation/middleware.py`。

本目录。密钥只从 `settings` 取，不写死、不进日志。

## 实现状态

✅ 所有三个模块已完整实现：
- `password.py`: bcrypt 密码哈希与核对
- `jwt.py`: HS256 JWT 令牌签发与校验
- `crypto.py`: Fernet 字段加解密及密钥管理

## 边界

| 在这里 | 不在这里 |
|--------|----------|
| 哈希密码、核对密码 | 用户表、注册/登录流程 |
| 签发 / 校验 JWT | 从 Header 取出 Bearer（那是 `http/deps`） |
| 把落库的密钥密文加解密 | 模型供应商、谁能看哪条密钥（业务模块） |
| 算法与密钥轮换的入口 | RBAC、角色、权限码 |

业务模块只调用这三个函数表面，不要自己引入第二套哈希或 JWT 库。

## password.py

注册时哈希，登录时核对。库用 bcrypt（`bcrypt` 包）。盐在哈希串里，不必另存。

```python
def hash_password(plain: str) -> str:
    """
    使用 bcrypt 哈希密码。
    
    Raises:
        ValueError: 空字符串或超过 72 字节
    """


def verify_password(
    plain: str,
    hashed: str,
) -> bool:
    """
    核对明文密码与哈希是否匹配。
    
    Raises:
        ValueError: 输入为空或哈希格式无效
    """
```

调用方是用户/认证模块的 service：存 `hashed`，永远不存明文。核对失败由业务抛「用户名或密码错误」，这里只返回 `bool`。不要在这里抛 HTTP 异常。

成本因子用库默认（12），不要按请求改。明文、哈希都不打日志。

**异常处理：**
- `hash_password()`: 空密码或超过 72 字节时抛 `ValueError`
- `verify_password()`: 输入为空或哈希格式无效时抛 `ValueError`，密码不匹配返回 `False`

## jwt.py

算法 HS256，与 [stack.md](../../../../docs/stack.md) 一致。密钥 `settings.jwt_secret`，有效期 `settings.jwt_expire_minutes`（默认 24h）。

载荷尽量瘦：

```json
{
  "sub": "usr.xxxx",
  "exp": 1770000000,
  "iat": 1769913600
}
```

`sub` 就是 `user_id`。现在不加角色、权限；要管理员再查库，不要把身份塞进 token 以免改权限还得等过期。

```python
def create_access_token(user_id: str) -> str:
    """
    生成 JWT 访问令牌。
    
    Raises:
        ValueError: user_id 为空
    """


def parse_access_token(token: str) -> str:
    """校验签名和过期，返回 user_id。
    
    Raises:
        jwt.ExpiredSignatureError: token 已过期
        jwt.InvalidTokenError: 签名错误、格式错误或 sub 缺失
        ValueError: token 为空
    """
```

谁调用：

- 登录成功：认证模块 service 调 `create_access_token`，把 token 放进响应 `data`。
- 每个需登录请求：`http/deps.py` 抽出 Bearer，调 `parse_access_token`，得到 `user_id`。

不在这里读 `Request`，不在这里认 Header。刷新令牌、多设备会话先不做；要做再加文件，不塞进这一个函数。

**异常处理：**
- 使用 PyJWT 原生异常，不包装
- `create_access_token()`: user_id 为空时抛 `ValueError`
- `parse_access_token()`: 
  - 已过期抛 `jwt.ExpiredSignatureError`
  - 签名错误/格式错误抛 `jwt.InvalidTokenError`
  - token 为空或缺少 sub 抛 `ValueError` 或 `jwt.InvalidTokenError`
- 调用方（`http/deps.py`）统一 catch 转成 401

**时间工具依赖：**
使用 `core/common/clock.py` 的 `now()` 和 `now_s()` 生成时间戳。

## crypto.py

给「必须落库但不能明文」的字段：模型供应商 API Key、同类密钥。算法 Fernet（AES-128-CBC + HMAC，密钥来自 `settings.crypto_key`）。`crypto_key` 用 urlsafe base64 的 32 字节，进程级一把钥匙。

```python
def encrypt(plain: str) -> str:
    """
    Fernet 加密字符串。
    
    Raises:
        ValueError: plain 为空
    """


def decrypt(ciphertext: str) -> str:
    """
    解密 Fernet 密文。
    
    Raises:
        InvalidToken: 密文被篡改、密钥错误或格式错误
        ValueError: ciphertext 为空
    """


def generate_crypto_key() -> str:
    """
    生成新的 Fernet 密钥（用于初始化或密钥轮换）。
    
    Notes:
        仅用于开发/运维工具，不在运行时调用
    """


def validate_crypto_key(key: str) -> None:
    """
    校验密钥格式是否合法（启动时调用）。
    
    Raises:
        ValueError: 密钥格式错误
    """
```

存库存密文；出站调供应商前再 `decrypt`。列表/日志只打掩码（后四位），解密结果不当作普通字符串传来传去、不进信封。

用户密码 **不用** 这套：密码只哈希、不可逆。`crypto.py` 是可逆的，只给还要拿去用的密钥。

**异常处理：**
- `encrypt()`: 空明文时抛 `ValueError`
- `decrypt()`: 空密文时抛 `ValueError`，解密失败抛 `cryptography.fernet.InvalidToken`
- `validate_crypto_key()`: 密钥格式错误时抛 `ValueError`

**启动时校验：**
在 `main.py` 启动时调用 `validate_crypto_key(settings.crypto_key)`，确保配置正确后再启动服务。

**密钥管理：**
- 当前为单密钥设计，不支持密钥轮换
- 使用 `generate_crypto_key()` 生成新密钥并设置到环境变量 `CRYPTO_KEY`
- 密钥应通过安全的配置管理工具管理，不进版本控制

## 和其它层怎么接

```
注册 / 改密     password.hash_password
登录核对       password.verify_password → jwt.create_access_token
请求鉴权       http/deps 取 Bearer → jwt.parse_access_token → user_id
密钥落库       crypto.encrypt
出站用密钥     crypto.decrypt（业务模块，用完即弃）
```

配置只认 Settings：`jwt_secret`、`jwt_expire_minutes`、`crypto_key`。测试传入假密钥，不要在 security 里写 `if test`。

## 依赖的时间工具

`jwt.py` 使用 `core/common/clock.py` 提供的时间工具：

```python
def now() -> datetime:
    """返回当前 UTC datetime 对象。"""

def now_s() -> int:
    """返回 Unix 秒时间戳（JWT 标准）。"""
```

这两个函数用于生成 JWT 的 `iat` 和 `exp` 时间戳，符合 RFC 7519 秒级精度要求。
