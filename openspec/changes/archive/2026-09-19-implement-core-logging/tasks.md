## 1. 核心模块实现

- [x] 1.1 创建 `backend/boagent/core/logging/` 目录结构
- [x] 1.2 实现 `context.py`：定义 `_trace_id_var` ContextVar，实现 `set_trace_id()`, `get_trace_id()`, `clear_trace_id()`
- [x] 1.3 实现 `filters.py`：实现 `TraceIdFilter` 类，自动生成 anonymous fallback 并设置回 context
- [x] 1.4 实现 `setup.py`：实现 `ColoredFormatter` 类和 `setup_logging()` 函数
- [x] 1.5 实现 `__init__.py`：暴露 `setup_logging`, `set_trace_id`, `get_trace_id`, `clear_trace_id`

## 2. 工具函数

- [x] 2.1 在 `context.py` 中实现 `new_id()` 函数，生成短 UUID（8 字符）

## 3. 配置

- [x] 3.1 在 `backend/boagent/core/config.py` 中添加 `LOG_COLOR` 配置项，默认值跟随 `ENV`

## 4. 中间件

- [x] 4.1 创建 `backend/boagent/core/middleware/request_trace.py`
- [x] 4.2 实现 `RequestTraceMiddleware` 类，设置 `request.{uuid}` trace_id，finally 清理

## 5. 应用集成

- [x] 5.1 修改 `backend/app/main.py`，在 `create_app()` 之前调用 `setup_logging()` 并设置 `boot.{uuid}` trace_id
- [x] 5.2 在 `create_app()` 中注册 `RequestTraceMiddleware`

## 6. 验证

- [x] 6.1 启动应用，检查启动日志格式是否正确，包含 `boot.{uuid}` trace_id
- [x] 6.2 发送 HTTP 请求，检查日志包含 `request.{uuid}` trace_id
- [x] 6.3 验证开发环境日志级别有颜色（LOG_COLOR=true）
- [x] 6.4 验证生产环境日志无颜色（LOG_COLOR=false）
- [x] 6.5 验证并发请求的 trace_id 互不干扰（启动两个并发请求，检查日志）
- [x] 6.6 验证业务代码可以正常使用 `logging.getLogger(__name__).info(...)` 且日志自动包含 trace_id

## 7. 文档

- [x] 7.1 确认 `backend/boagent/core/logging/logging.md` 与实现一致
- [x] 7.2 在 `logging.md` 中添加使用示例（后台任务、测试如何手动设置 trace_id）
