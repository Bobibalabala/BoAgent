# unified-logging Specification

## Purpose
TBD

## Requirements

### Requirement: Unified log format

系统的所有日志 SHALL 使用统一的格式输出，包含时间戳、毫秒、日志级别、trace_id、线程信息和消息内容。

#### Scenario: 日志输出格式正确

- **WHEN** 任何模块调用 `logger.info('message')`
- **THEN** 日志输出格式为 `%(asctime)s.%(msecs)03d  %(levelname)s [TID: %(tid)s] [%(threadName)s_%(thread)d] %(message)s`

#### Scenario: 时间戳包含毫秒

- **WHEN** 日志输出
- **THEN** 时间戳格式为 `YYYY-MM-DD HH:MM:SS.mmm`（毫秒精度）

### Requirement: 强制 trace_id

每条日志 MUST 包含 trace_id，格式为 `{prefix}.{uuid}`。

#### Scenario: HTTP 请求自动设置 trace_id

- **WHEN** HTTP 请求到达
- **THEN** trace_id 格式为 `request.{uuid}`，所有该请求产生的日志自动包含此 trace_id

#### Scenario: 后台任务设置 trace_id

- **WHEN** 后台任务启动
- **THEN** 任务入口调用 `set_trace_id(f"task.{uuid}")`，所有该任务产生的日志包含此 trace_id

#### Scenario: 进程启动设置 trace_id

- **WHEN** 进程启动
- **THEN** `main.py` 调用 `set_trace_id(f"boot.{uuid}")`，启动阶段日志包含此 trace_id

#### Scenario: 测试设置 trace_id

- **WHEN** 测试用例运行
- **THEN** 测试 fixture 调用 `set_trace_id(f"test.{uuid}")`，测试日志包含此 trace_id

#### Scenario: 未设置 trace_id 自动生成 fallback

- **WHEN** 业务代码打日志但未设置 trace_id
- **THEN** `TraceIdFilter` 自动生成 `anonymous.{uuid}` 并设置回 context，同一调用栈后续日志复用此 ID

### Requirement: 并发隔离

trace_id SHALL 在并发环境下完全隔离，不同请求/任务的 trace_id 互不干扰。

#### Scenario: 异步请求 trace_id 隔离

- **WHEN** 请求 A 设置 `trace_id="request.A"` 并 await，请求 B 设置 `trace_id="request.B"` 并执行
- **THEN** 请求 A 恢复后，其日志的 trace_id 仍为 `request.A`，未被 B 污染

#### Scenario: 同步路由 trace_id 隔离

- **WHEN** FastAPI 同步路由在线程池中执行
- **THEN** 不同线程的请求 trace_id 按线程隔离

#### Scenario: Middleware 清理 trace_id

- **WHEN** 请求处理完成（无论成功或异常）
- **THEN** `RequestTraceMiddleware` 在 `finally` 块中调用 `clear_trace_id()`，防止 context 污染

### Requirement: 日志级别控制

日志级别 SHALL 仅在 `setup_logging()` 中统一配置，业务代码不修改级别。

#### Scenario: 开发环境 DEBUG 级别

- **WHEN** `settings.ENV == 'dev'`
- **THEN** root logger 级别设为 `logging.DEBUG`

#### Scenario: 生产环境 INFO 级别

- **WHEN** `settings.ENV != 'dev'`
- **THEN** root logger 级别设为 `logging.INFO`

### Requirement: 颜色输出

开发环境 SHALL 对日志级别渲染颜色，生产环境关闭颜色。

#### Scenario: 开发环境颜色映射

- **WHEN** `settings.LOG_COLOR == True`
- **THEN** 日志级别按以下颜色渲染：DEBUG=青色、INFO=绿色、WARNING=黄色、ERROR=红色、CRITICAL=紫色

#### Scenario: 生产环境无颜色

- **WHEN** `settings.LOG_COLOR == False`
- **THEN** 日志输出不包含 ANSI 转义码

#### Scenario: 只对 levelname 渲染颜色

- **WHEN** 使用 `ColoredFormatter`
- **THEN** 只有 `%(levelname)s` 字段包含 ANSI 转义码，其它字段（时间戳、trace_id、消息）保持原样

### Requirement: 零侵入业务代码

业务模块 SHALL 只需 `import logging` 即可使用统一日志系统，无需额外配置或传参。

#### Scenario: 业务代码正常使用

- **WHEN** 业务模块执行 `logger = logging.getLogger(__name__)` 和 `logger.info('message')`
- **THEN** 日志自动包含 trace_id，格式统一，无需手动传递任何参数

#### Scenario: 不需要导入 core.logging

- **WHEN** 业务代码打日志（99% 的情况）
- **THEN** 只 `import logging` 即可，不需要 `from boagent.core.logging import ...`

### Requirement: 幂等性

`setup_logging()` SHALL 支持重复调用而不产生副作用。

#### Scenario: 重复调用清理旧配置

- **WHEN** `setup_logging()` 被多次调用（如测试或热重载）
- **THEN** 清理 root logger 的旧 Handler，避免日志重复输出

### Requirement: 对外接口

`core/logging` SHALL 暴露最小化接口，业务代码仅在特殊场景使用。

#### Scenario: 暴露的函数

- **WHEN** 外部需要导入 `core/logging`
- **THEN** 仅暴露 `setup_logging`、`set_trace_id`、`get_trace_id`、`clear_trace_id` 四个函数

#### Scenario: 手动设置 trace_id 场景

- **WHEN** CLI 工具、后台任务、测试需要手动设置 trace_id
- **THEN** 调用 `from boagent.core.logging import set_trace_id` 并调用 `set_trace_id(f"task.{uuid}")`
