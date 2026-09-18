# core/security

密码、令牌、字段加密。只提供算法，**不管这条路由能不能进、这个用户是不是管理员**。准入在 `core/http/deps.py` 和各模块 `presentation/middleware.py`。

本目录。密钥只从 `settings` 取，不写死、不进日志。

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
    ...


def verify_password(
    plain: str,
    hashed: str,
) -> bool:
    ...
```

调用方是用户/认证模块的 service：存 `hashed`，永远不存明文。核对失败由业务抛「用户名或密码错误」，这里只返回 `bool`。不要在这里抛 HTTP 异常。

成本因子用库默认即可，不要按请求改。明文、哈希都不打日志。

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
    ...


def parse_access_token(token: str) -> str:
    """校验签名和过期，返回 user_id。

    失败抛安全层异常（过期 / 伪造），由 http/deps 转成未登录。
    """
```

谁调用：

- 登录成功：认证模块 service 调 `create_access_token`，把 token 放进响应 `data`。
- 每个需登录请求：`http/deps.py` 抽出 Bearer，调 `parse_access_token`，得到 `user_id`。

不在这里读 `Request`，不在这里认 Header。刷新令牌、多设备会话先不做；要做再加文件，不塞进这一个函数。

## crypto.py

给「必须落库但不能明文」的字段：模型供应商 API Key、同类密钥。算法 Fernet（AES-128-CBC + HMAC，密钥来自 `settings.crypto_key`）。`crypto_key` 用 urlsafe base64 的 32 字节，进程级一把钥匙。

```python
def encrypt(plain: str) -> str:
    ...


def decrypt(token: str) -> str:
    ...
```

存库存密文；出站调供应商前再 `decrypt`。列表/日志只打掩码（后四位），解密结果不当作普通字符串传来传去、不进信封。

用户密码 **不用** 这套：密码只哈希、不可逆。`crypto.py` 是可逆的，只给还要拿去用的密钥。

## 和其它层怎么接

```
注册 / 改密     password.hash_password
登录核对       password.verify_password → jwt.create_access_token
请求鉴权       http/deps 取 Bearer → jwt.parse_access_token → user_id
密钥落库       crypto.encrypt
出站用密钥     crypto.decrypt（业务模块，用完即弃）
```

配置只认 Settings：`jwt_secret`、`jwt_expire_minutes`、`crypto_key`。测试传入假密钥，不要在 security 里写 `if test`。
