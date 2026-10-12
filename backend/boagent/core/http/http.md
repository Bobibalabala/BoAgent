# core/http

HTTP 协议层。管全站 Depends（这个请求算谁）和统一信封（返回长什么样）。不管业务、不管路由风格。

本目录。异常处理器由 `main.py` 注册。

**当前落地：** 信封、`AppError`、handlers。`deps.py`（JWT）等账号模块再做。

## 全站 Depends

FastAPI 依赖，挂在包住 `/api/v1` 的 router 上。现在全站只要一种：鉴权。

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
| 全站 Depends | 当前用户是谁 | `core/http/deps.py`（未做） |
| 模块 `router.dependencies` | 只要管理员、模块审计、模块限流 | 该模块 `presentation/middleware.py` |
| 单条路由 `Depends` | 例外 | 该路由 |

全站不把限流、分页、语言塞进 `deps.py`。鉴权用 Depends、不用中间件。

## 统一信封

所有 HTTP JSON（成功和失败）同一形状。字段约定见 [stack.md](../../../../docs/stack.md)：

```json
{
  "code": 0,
  "message": "ok",
  "request_id": "req.xxxx",
  "data": {},
  "timestamp": "2026-09-18T01:23:45.123+00:00"
}
```

| 字段 | 含义 |
|------|------|
| `code` | 成功 `0`；失败见下表 |
| `message` | 短句；成功默认 `'ok'` |
| `request_id` | 中间件写入；没有则为 `'-'` |
| `data` | 业务体；失败为 `null`。分页为 `{ "items", "total" }` |
| `timestamp` | 信封时间，UTC ISO（毫秒）；领域对象时间仍是毫秒整数 |

成功：endpoint `return ok(request, data)` 或 `page(request, items, total)`。失败：抛 `AppError` 子类，`handlers.py` 收成同一形状（含校验失败和兜底 500）。不要在中间件里拼错误 JSON，也不要在 service 里 `return JSONResponse`。

## 异常与码

`exceptions.py` 基类 `AppError`：`status`（HTTP）、`code`（信封业务码）、`message`。模块自定义异常必须继承它。handlers 只登记 `AppError`。

通用码：`{HTTP 状态}{两位序号}`。后两位 `00` 只给 core。模块用 `01`–`99`，写在该模块 `api.md`。

| 情况 | `status` | `code` | 默认 `message` | 类型 |
|------|----------|--------|----------------|------|
| 成功 | `200` | `0` | `ok` | `ok()` / `page()` |
| 输入校验失败 | `400` | `40000` | `bad request` | `BadRequestError` |
| 未找到 | `404` | `40400` | `not found` | `NotFoundError` |
| 冲突 | `409` | `40900` | `conflict` | `ConflictError` |
| 未登录或凭证无效 | `401` | `40100` | `unauthorized` | `UnauthorizedError` |
| 已认证但无权访问 | `403` | `40300` | `forbidden` | `ForbiddenError` |
| 校验失败 | `422` | `42200` | `validation failed` | `RequestValidationError` → handler |
| 未捕获 | `500` | `50000` | `internal error` | 兜底 handler |

```json
{
  "code": 40400,
  "message": "not found",
  "request_id": "-",
  "data": null,
  "timestamp": "2026-09-18T01:23:45.123+00:00"
}
```

模块例：`class AgentNotFoundError(NotFoundError)` 使用 `code=40401`，不要占用 `40400`。

## 文件

| 文件 | 作用 | 本次 |
|------|------|------|
| `deps.py` | 全站 Depends，解析 JWT → `user_id` | 不做 |
| `exceptions.py` | `AppError` 及通用子类 | 做 |
| `handlers.py` | 异常 → 信封 | 做 |
| `responses.py` | `ok` / `page` | 做 |

`GET /health` 挂在 app 上，不鉴权，返回 `ok(..., {"status": "ok"})`。

## 和请求链路怎么接

```
中间件            request_id / CORS / Session（request_id 未做时信封为 '-'）
全站 Depends      确认 user_id（未做）
endpoint          只返回 data（经 ok / page）
responses         成功 → 信封
handlers          AppError / 校验 / 未捕获 → 同一信封
```
