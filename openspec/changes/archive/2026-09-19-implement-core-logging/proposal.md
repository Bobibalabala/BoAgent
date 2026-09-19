## Why

项目当前缺少统一的日志系统，各模块日志格式不一致，缺乏请求追踪能力，难以排查问题。需要建立 `core/logging` 模块，提供统一格式、强制追踪 ID、并发安全的日志基础设施。

## What Changes

- 新增 `backend/boagent/core/logging/` 模块，包含 context.py、filters.py、setup.py、__init__.py
- 实现基于 `contextvars.ContextVar` 的 trace_id 管理，保证异步环境下的并发隔离
- 实现 `TraceIdFilter`，自动为每条日志注入 trace_id，未设置时自动生成 `anonymous.{uuid}` fallback
- 实现 `ColoredFormatter`，开发环境对日志级别渲染颜色
- 新增 `RequestTraceMiddleware` 中间件，为每个 HTTP 请求设置 `request.{uuid}` 格式的 trace_id
- 修改 `main.py`，在 `create_app()` 之前调用 `setup_logging()` 并设置 `boot.{uuid}` trace_id
- 新增配置项 `LOG_COLOR`（dev 默认 true，prod 默认 false）

## Capabilities

### New Capabilities

- `unified-logging`: 统一日志格式、trace_id 管理、颜色输出、并发安全机制

### Modified Capabilities

## Impact

- 影响 `backend/boagent/core/logging/`（新建目录）
- 影响 `backend/boagent/core/middleware/`（新增 RequestTraceMiddleware）
- 影响 `backend/boagent/core/config.py`（新增 LOG_COLOR 配置）
- 影响 `backend/app/main.py`（添加 setup_logging 调用）
- 所有业务模块透明受益，无需改动（只需 `import logging` 正常使用）
