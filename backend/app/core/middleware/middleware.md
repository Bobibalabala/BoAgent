# core/middleware

Starlette 全站中间件。只放 **必须包住整段请求、且不关心是哪条路由** 的事。认得到「这条是登录 / 只要管理员」的，用 Depends，不要再 `add_middleware`。

本目录。在 `main.py` 注册。只包 HTTP。

## 边界

| 在这里 | 不在这里 |
|--------|----------|
| request_id、CORS、请求级 Session/UoW | 鉴权（`http/deps.py`） |
| 包住所有 HTTP，含 404、校验失败 | 模块审计、模块限流 |
| 往 `request.state` 挂全站上下文 | 拼成功/失败信封（`http/responses`、`handlers`） |

不要为每个模块再加一层中间件。

## 注册顺序

Starlette **后添加的先执行**（洋葱，从外到内）。`main.py` 按这个顺序 `add_middleware`：

```python
app.add_middleware(SessionMiddleware)      # 最内：贴着路由
app.add_middleware(CORSMiddleware)
app.add_middleware(RequestIdMiddleware)    # 最外：最先见到请求
```

请求实际经过：

```
RequestId → CORS → Session/UoW → 路由 / Depends
                ← 原路返回（UoW 先收尾）
```

request_id 在最外，后面的日志和信封都能用到号。Session 在最内，业务跑完立刻 commit/rollback，再交给外层写响应头。

## request_id.py

没有就生成一个（`{prefix}.{random}`，如 `req.xxxx`），有传入则沿用（例如 `X-Request-ID`）。写入 `request.state.request_id`，响应头带回，日志从这里取。

不校验业务、不碰数据库。WebSocket 握手也走 HTTP 中间件，同样打号。

## cors.py

用 Starlette 的 `CORSMiddleware`，允许来源来自 `settings.cors_origins`。本文件只负责用 Settings 把它配出来，不写一套自己的跨域逻辑。

本地默认 `http://localhost:7777`。不要 `allow_origins=['*']` 再配 `allow_credentials=True`。

## session.py

一次 HTTP 请求绑定一个 UoW / Session，实现见 [db.md](../db/db.md)。

```python
async def dispatch(self, request, call_next):
    with UnitOfWork() as uow:
        request.state.uow = uow
        return await call_next(request)
```

后续 repo 从 `request.state.uow.session` 取 Session，不要再开一个。`call_next` 正常返回 → `commit`；里面抛未捕获异常 → `rollback`，再交给 `http/handlers`。中间件不拼 JSON。

登录/注册也走这层：它们可能写用户表，需要同一套事务。鉴权跳过的是 Depends，不是 Session。

非 HTTP 入口没有 `request.state`，以后若有队列任务，自己 `with UnitOfWork()`。

## 和 Depends 怎么分工

```
中间件（不认路由）     request_id / CORS / UoW
全站 Depends           JWT → user_id
模块 presentation/middleware.py    只要管理员、模块审计
```

中间件不能代替鉴权：它看不见「这条是登录，不要验 token」。
