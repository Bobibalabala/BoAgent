## Why

还没有用户模块，但所有 HTTP JSON 都要同一套信封，模块异常也要有统一父类。现在先落地信封、基类异常和处理器，鉴权 Depends 留到账号模块。

## What Changes

- 实现 `core/http/exceptions.py`：基类 `AppError`（字段 `status` / `code` / `message`），以及通用子类 `NotFoundError`、`ConflictError`。
- 实现 `core/http/responses.py`：信封模型、`ok()`、`page()`。
- 实现 `core/http/handlers.py`：处理 `AppError`、校验失败、未捕获异常，一律收成同一信封。
- `main.py` 注册上述处理器；增加不鉴权的 `GET /health` 便于看成功信封。
- 更新 `backend/boagent/core/http/http.md` 与实现一致。
- **不做** `deps.py` / JWT / middleware。

## Capabilities

### New Capabilities

- `http-envelope`: 统一 HTTP JSON 信封、核心异常码、异常转信封。

### Modified Capabilities

- （无）

## Impact

- 代码：`backend/boagent/core/http/{exceptions,handlers,responses}.py`，`backend/boagent/main.py`。
- 文档：`backend/boagent/core/http/http.md`。
- 测试：`backend/tests/` 下针对信封与 handler 的用例。
- 后续模块自定义异常继承 `AppError`，handlers 不必每加一种就改。
