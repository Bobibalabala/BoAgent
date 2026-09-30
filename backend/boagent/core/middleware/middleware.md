# core/middleware

Starlette 中间件。分两类：

1. **全站中间件**（本目录）：包住整段请求，不关心是哪条路由。在 `main.py` 注册。
2. **模块中间件**（`modules/.../presentation/middleware.py`）：只作用于特定模块路由。在模块 router 注册。

认得到「这条是登录 / 只要管理员」的，用 Depends，不要再 `add_middleware`。

## 边界

| 在这里（全站中间件） | 不在这里 |
|--------|----------|
| trace_id、CORS、请求级 Session/UoW | 鉴权（`http/deps.py`） |
| 包住所有 HTTP，含 404、校验失败 | 模块审计、模块限流、模块权限 |
| 往 `request.state` 挂全站上下文 | 拼成功/失败信封（`http/responses`、`handlers`） |

模块级的审计、限流、权限用 **模块中间件**（继承 `base.py` 的基类）。

## 注册顺序

Starlette **后添加的先执行**（洋葱，从外到内）。`main.py` 按这个顺序 `add_middleware`：

```python
app.add_middleware(SessionMiddleware)       # 最内：贴着路由
app.add_middleware(CORSMiddleware)
app.add_middleware(RequestTraceMiddleware)  # 最外：最先见到请求
```

请求实际经过：

```
RequestTrace → CORS → Session/UoW → 路由 / Depends
                    ← 原路返回（UoW 先收尾）
```

trace_id 在最外，后面的日志和信封都能用到号。Session 在最内，业务跑完立刻 commit/rollback，再交给外层写响应头。

## request_trace.py

生成 trace_id（`request.{uuid}`），用于全链路日志追踪。写入日志上下文，请求结束时清理。

不写 `request.state`（日志系统用 contextvars），不碰数据库。WebSocket 握手也走 HTTP 中间件，同样打号。

## cors.py

用 Starlette 的 `CORSMiddleware`，允许来源来自 `settings.cors_origins`。本文件只负责用 Settings 把它配出来，不写一套自己的跨域逻辑。

本地默认 `http://localhost:7777`。不要 `allow_origins=['*']` 再配 `allow_credentials=True`。

## session.py

一次 HTTP 请求绑定一个 UoW / Session，实现见 [database.md](../infra/database/database.md)。

它是**纯 ASGI 中间件**，不是 `BaseHTTPMiddleware`：异步 `AsyncSession` 不能跨 Starlette 的 portal 边界，用 `BaseHTTPMiddleware` 会在 `call_next` 后拿到失效的 Session。

```python
class SessionMiddleware:
    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            await self.app(scope, receive, send)
            return
        request = Request(scope, receive=receive)
        uow = UnitOfWork()
        await uow.__aenter__()
        request.state.uow = uow
        status: int | None = None

        async def send_with_status(message):
            nonlocal status
            if message['type'] == 'http.response.start':
                status = message['status']
            await send(message)

        try:
            await self.app(scope, receive, send_with_status)
            if status is not None and status < 400:
                await uow.acommit()
            else:
                await uow.arollback()
        except Exception:
            await uow.arollback()
            raise
        finally:
            await uow.session.close()
```

**提交判据是响应状态码，不是异常。** 业务失败走 `AppError`，由 `http/handlers` 转成 4xx/5xx 信封——异常在到达本中间件之前就被 handler 消化掉了，`except` 分支根本看不到。所以按「`http.response.start` 的状态 < 400 则 commit，否则 rollback」判断，才能让冲突、校验失败、未授权这类请求正确回滚。真出现未捕获异常（handler 也没接住）时，`except` 分支兜底回滚后再向上抛。

中间件不拼 JSON，也不吞异常。后续 repo 从 `request.state.uow.session` 取 Session，不要再开一个。

登录/注册也走这层：它们可能写用户表，需要同一套事务。鉴权跳过的是 Depends，不是 Session。

非 HTTP 入口没有 `request.state`，以后若有队列任务，自己 `with UnitOfWork()`。


## base.py

模块中间件基类。模块的审计、权限、限流、监控等中间件从这里继承。

### ModuleMiddlewareBase（通用基类）

所有模块中间件的共同基础：

```python
class ModuleMiddlewareBase(BaseHTTPMiddleware):
    """模块中间件通用基类。
    
    提供：
    - 生命周期钩子 (before_request / after_response / cleanup)
    - 统一错误处理 (on_error)
    """
    
    async def dispatch(self, request, call_next):
        try:
            await self.before_request(request)
            response = await call_next(request)
            await self.after_response(request, response)
            return response
        except Exception as e:
            return await self.on_error(request, e)
        finally:
            await self.cleanup(request)
    
    # 子类覆盖这些钩子
    async def before_request(self, request): pass
    async def after_response(self, request, response): pass
    async def on_error(self, request, exc): raise exc
    async def cleanup(self, request): pass
```

### AuditMiddlewareBase（审计基类）

模块审计中间件继承此类，定义 `collect_audit_data` 返回审计数据：

```python
class AuditMiddlewareBase(ModuleMiddlewareBase):
    async def before_request(self, request):
        request.state.audit_start = time.time()
    
    async def after_response(self, request, response):
        duration = time.time() - request.state.audit_start
        audit_data = await self.collect_audit_data(request, response, duration)
        await self.save_audit_log(audit_data)
    
    async def collect_audit_data(self, request, response, duration) -> dict:
        """子类覆盖，返回审计数据。"""
        raise NotImplementedError
```

**示例**（agents 模块）：

```python
# modules/agents/presentation/middleware.py
class AgentsAuditMiddleware(AuditMiddlewareBase):
    async def collect_audit_data(self, request, response, duration):
        body = await request.json()
        return {
            "user_id": request.state.user.id,
            "model": body.get("model"),
            "tokens": response.headers.get("X-Tokens-Used"),
            "duration": duration
        }
```

### PermissionMiddlewareBase（权限基类）

模块权限中间件继承此类，定义 `check_permission` 返回 True/False：

```python
class PermissionMiddlewareBase(ModuleMiddlewareBase):
    async def before_request(self, request):
        user = getattr(request.state, 'user', None)
        if not user:
            raise HTTPException(401, "Unauthorized")
        
        if not await self.check_permission(request, user):
            raise HTTPException(403, "Forbidden")
    
    async def check_permission(self, request, user) -> bool:
        """子类覆盖，返回是否有权限。"""
        raise NotImplementedError
```

**示例**（admin 模块）：

```python
# modules/admin/presentation/middleware.py
class AdminOnlyMiddleware(PermissionMiddlewareBase):
    async def check_permission(self, request, user):
        return user.role == 'admin'
```

### RateLimitMiddlewareBase（限流基类）

模块限流中间件继承此类，定义 `get_rate_limit_key` 和 `get_rate_limit`：

```python
class RateLimitMiddlewareBase(ModuleMiddlewareBase):
    async def before_request(self, request):
        key = await self.get_rate_limit_key(request)
        limit = await self.get_rate_limit()
        
        if not await self.check_rate_limit(key, limit):
            raise HTTPException(429, "Too Many Requests")
    
    async def get_rate_limit_key(self, request) -> str:
        """子类覆盖，返回限流维度（如 user_id:model）。"""
        raise NotImplementedError
    
    async def get_rate_limit(self) -> tuple[int, int]:
        """子类覆盖，返回 (次数, 时间窗口秒数)。"""
        raise NotImplementedError
```

**示例**（agents 模块）：

```python
# modules/agents/presentation/middleware.py
class AgentsRateLimitMiddleware(RateLimitMiddlewareBase):
    async def get_rate_limit_key(self, request):
        body = await request.json()
        return f"{request.state.user.id}:{body.get('model')}"
    
    async def get_rate_limit(self):
        return (100, 60)  # 每分钟 100 次
```

### MetricsMiddlewareBase（监控基类）

模块监控中间件继承此类，定义 `get_metric_tags` 返回监控标签：

```python
class MetricsMiddlewareBase(ModuleMiddlewareBase):
    async def before_request(self, request):
        request.state.metrics_start = time.time()
    
    async def after_response(self, request, response):
        duration = time.time() - request.state.metrics_start
        tags = await self.get_metric_tags(request, response)
        await self.record_metrics(duration, response.status_code, tags)
    
    async def get_metric_tags(self, request, response) -> dict:
        """子类覆盖，返回监控标签（如模块名、操作类型）。"""
        raise NotImplementedError
```

**示例**（workflows 模块）：

```python
# modules/workflows/presentation/middleware.py
class WorkflowsMetricsMiddleware(MetricsMiddlewareBase):
    async def get_metric_tags(self, request, response):
        return {
            "module": "workflows",
            "operation": request.url.path.split("/")[-1]
        }
```

### 模块中间件注册

在模块的 `router.py` 注册：

```python
# modules/agents/presentation/router.py
from .middleware import AgentsAuditMiddleware, AgentsRateLimitMiddleware

router = APIRouter()

# 注册模块中间件（顺序可根据需求调整）
router.add_middleware(AgentsRateLimitMiddleware)  # 可选：限流
router.add_middleware(AgentsAuditMiddleware)      # 可选：审计
```

**注册顺序建议**（非强制）：
- 限流：最外层，尽早拒绝超量请求
- 权限：中间层，避免审计未授权请求
- 审计：最内层，记录完整的请求上下文
- 监控：任意位置

模块开发者可根据实际需求调整顺序或省略某些中间件。

## 和 Depends 怎么分工

| 层级 | 职责 | 示例 |
|------|------|------|
| **全站中间件**（本目录） | 不认路由，包住所有请求 | trace_id、CORS、UoW |
| **全站 Depends**（`http/deps.py`） | 认路由，但全站通用 | JWT 解析 → user_id |
| **模块中间件**（`modules/.../middleware.py`） | 只作用于特定模块 | 模块审计、模块限流、模块权限 |
| **模块 Depends**（`modules/.../presentation/deps.py`） | 模块内细粒度控制 | 某个路由要管理员 |

**为什么中间件不能代替鉴权**：中间件看不见「这条是登录，不要验 token」。鉴权用 Depends，它可以按路由选择性跳过。

**为什么要分全站和模块中间件**：模块审计、限流的逻辑各不相同（agents 审计记录模型，workflows 审计记录步骤），不适合放在全站中间件里用 if/elif 判断路由。

## 架构图

```
请求进入
  ↓
┌──────────────────────────────────────────────┐
│ 全站中间件（core/middleware）                 │
│  RequestTrace → CORS → Session/UoW           │
└──────────────────────────────────────────────┘
  ↓
┌──────────────────────────────────────────────┐
│ 路由分发（main.py include_router）            │
└──────────────────────────────────────────────┘
  ↓
┌──────────────────────────────────────────────┐
│ 模块中间件（modules/.../middleware）          │
│  AgentsRateLimit → AgentsAudit               │
└──────────────────────────────────────────────┘
  ↓
┌──────────────────────────────────────────────┐
│ 路由处理器（modules/.../router.py）           │
│  + 全站 Depends（JWT）                        │
│  + 模块 Depends（细粒度权限）                 │
└──────────────────────────────────────────────┘
  ↓
业务逻辑
```
