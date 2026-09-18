## Context

`core/http` 四个文件目前只有模块 docstring。`stack.md` 已规定信封 `{ code, message, request_id, data, timestamp }`。尚无用户模块，全站 JWT Depends 不做。模块化单体的自定义异常需要一个稳定父类，避免每个模块自己 `HTTPException`。

## Goals / Non-Goals

**Goals:**

- 成功与失败 HTTP JSON 同一信封。
- `AppError` 作为所有业务/协议错误的基类；handlers 只登记基类。
- 核心通用码占用 `{status}00`；模块细分用 `{status}01`–`{status}99`。
- `GET /health` 可观察成功信封。

**Non-Goals:**

- `deps.py`、JWT、登录/注册路由。
- `core/middleware`（request_id 暂可缺失）。
- 业务模块异常子类（只提供基类和两个通用子类）。

## Decisions

### 1. 异常字段用 `status` 而不是 `http_status`

信封已有 `code`。HTTP 状态叫 `status`，避免 `http_status` 冗长。handlers 用 `exc.status` 设响应状态码，用 `exc.code` 填信封。

备选：`http_status` 更不容易和信封搞混。弃用：项目里约定短名，文档写清即可。

### 2. 通用码 `{HTTP status}{两位序号}`，`00` 归 core

- 成功：`code = 0`（不是 `20000`）。
- 核心通用：`40400` / `40900` / `42200` / `50000`。
- 模块：同一 HTTP 下 `01`–`99`，在该模块 `docs/modules/<name>/api.md` 登记。
- 校验失败与未捕获不是 `AppError`，码写在对应 handler。

备选：独立错误码段（1xxxx）。弃用：已有 `40401` 举例，和 HTTP 对齐更好查。

### 3. 这次只建 `NotFoundError`、`ConflictError`

未登录 / 无权限等账号模块再加 `40100` / `40300` 子类。

### 4. 成功用 `ok()` / `page()`，失败只抛异常

路由 `return ok(request, data)`。service 抛 `AppError`。不用响应中间件包裸 dict（与「中间件不拼 JSON」一致）。

分页 `data`：`{ "items": [...], "total": N }`。

### 5. `request_id` 从 `request.state` 取，没有则 `'-'`

等 request_id 中间件后再自动带上，本次不实现 middleware。

### 6. `GET /health` 不挂鉴权

`create_app` 直接挂在 app 上（或无 Depends 的 router），返回 `ok(..., {"status": "ok"})`。

## Risks / Trade-offs

- [模块码段撞车] → 各模块在 api.md 登记；core 永不占用非 `00`。
- [无 request_id 中间件时信封为 `'-'`] → 可接受；中间件提案补上。
- [FastAPI 默认 OpenAPI 仍可能展示旧错误模型] → 本次不追求文档 UI 完美，以实际 JSON 为准。

## Migration Plan

新项目，无线上兼容问题。落地后新模块禁止直接 `HTTPException`，一律 `AppError` 子类。

## Open Questions

- 无。校验失败的 `message` 用固定短句 `'validation failed'`，细节可放 `data`（本次 `data` 仍为 `null`，避免过早暴露内部字段名）。
