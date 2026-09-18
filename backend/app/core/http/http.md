# core/http

HTTP 协议层。管两件事：**全站 Depends（这个请求算谁）** 和 **统一信封（返回长什么样）**。不管业务、不管路由风格。

本目录。异常处理器由 `main.py` 注册。

## 全站 Depends

FastAPI 依赖，挂在包住 `/api/v1` 的 router 上，默认每条业务接口先跑一遍。现在全站只要一种：鉴权。

写在 `deps.py`：从 `Authorization: Bearer <jwt>` 解析出 `user_id`。验签失败或过期抛未登录异常，由 `handlers.py` 收成信封。JWT 的签/验算法在 `core/security/jwt.py`，这里只调用。

```python
api = APIRouter(
    prefix='/api/v1',
    dependencies=[Depends(get_current_user_id)],
)
```

登录、注册挂在 **没有** 这层 `dependencies` 的 router 上。endpoint 若还要 `user_id`，再声明一次 `Depends(get_current_user_id)`，同一次请求会复用结果。

| 层级 | 有什么 | 写在哪 |
|------|--------|--------|
| 全站 Depends | 当前用户是谁 | `core/http/deps.py` |
| 模块 `router.dependencies` | 只要管理员、模块审计、模块限流 | 该模块 `presentation/middleware.py` |
| 单条路由 `Depends` | 例外 | 该路由 |

全站不把限流、分页、语言塞进 `deps.py`。鉴权用 Depends、不用中间件，否则登录也会被拦。

## 统一信封

所有 HTTP JSON（成功和失败）同一形状。字段约定见 [stack.md](../../../../docs/stack.md)：

```json
{
  "code": 0,
  "message": "ok",
  "request_id": "req.xxxx",
  "data": {},
  "timestamp": "2026-09-18T01:23:45.123+08:00"
}
```

| 字段 | 含义 |
|------|------|
| `code` | 成功 `0`；失败非 0，与 HTTP status 配合 |
| `message` | 短句，给人或前端 |
| `request_id` | 中间件写入，信封抄出来 |
| `data` | 业务体；失败一般为 `null` |
| `timestamp` | 信封时间，ISO；领域对象的创建/更新仍是毫秒整数 |

成功：endpoint 只返回 `data` 里的内容，`responses.py` 包一层。失败：service 抛 `exceptions.py` 里的类型，`handlers.py` 转成同一形状（含 Pydantic 校验失败和兜底 500）。不要在中间件里拼错误 JSON，也不要在 service 里 `return JSONResponse`。

```json
{
  "code": 40401,
  "message": "agent not found",
  "request_id": "req.a1b2",
  "data": null,
  "timestamp": "2026-09-18T01:23:45.123+08:00"
}
```

## 文件

| 文件 | 作用 |
|------|------|
| `deps.py` | 全站 Depends，解析 JWT → `user_id` |
| `exceptions.py` | 未找到、冲突、未登录等错误类型 |
| `handlers.py` | 异常 → 信封；校验失败、未捕获异常 |
| `responses.py` | 成功 / 分页包装 |

## 和请求链路怎么接

```
中间件            request_id / CORS / Session
全站 Depends      确认 user_id（登录接口跳过）
endpoint          只返回 data
responses         成功 → 信封
handlers          异常 → 同一信封
```

`deps.py` 不管响应形状；`responses.py` / `handlers.py` 不管调用方是谁。
