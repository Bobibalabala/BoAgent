## Context

项目当前缺少统一的日志系统：
- 各模块日志格式不一致，难以统一解析和查询
- 缺乏请求追踪能力，无法串联一次请求的完整调用链
- 异步环境下的日志上下文管理不清晰
- 开发环境日志可读性差，缺少视觉辅助

技术栈：
- FastAPI（异步 Web 框架，基于 uvicorn ASGI 服务器）
- Python 标准库 logging
- asyncio（协程并发模型）

约束：
- 必须支持异步环境（FastAPI 异步路由）
- 必须支持同步环境（FastAPI 同步路由在线程池中执行）
- 不能依赖第三方 APM/追踪服务（如 OpenTelemetry），保持简单
- 业务代码零侵入（只 `import logging` 即可使用）

## Goals / Non-Goals

**Goals:**
- 提供统一的日志格式，便于解析和查询
- 强制每条日志包含 trace_id，实现请求追踪
- 保证异步/同步环境下的并发安全
- 开发环境提供颜色输出，提升可读性
- 业务代码零侵入，不改变现有 logging 使用方式
- 自动 fallback 机制，忘记设置 trace_id 时自动生成

**Non-Goals:**
- 不实现日志上报（如发送到 ELK、Loki）
- 不实现分布式追踪（如 OpenTelemetry trace/span）
- 不实现日志采样或过滤
- 不实现结构化日志（如 JSON 日志），当前阶段保持文本格式
- 不管理业务打点文案（业务自己决定打什么）

## Decisions

### 决策 1：使用 contextvars.ContextVar 管理 trace_id

**选择：** `contextvars.ContextVar`

**理由：**
- **异步安全**：每个 asyncio.Task 自动创建独立 context，不同请求的 trace_id 完全隔离
- **线程安全**：FastAPI 同步路由在线程池中执行，ContextVar 也支持按线程隔离
- **自动传播**：整个调用链自动可见，不需要在每个函数签名中传递 trace_id

**备选方案：**
- `threading.local`：异步环境下会失效（多个 Task 在同一线程上交替执行时会互相覆盖）
- 全局变量：完全不安全，并发请求会混乱
- 显式传参：需要修改所有函数签名，侵入性太强

**权衡：**
- ✅ 完美支持异步 + 多线程
- ⚠️ 后台任务（`asyncio.create_task`）需要手动设置 trace_id（因为新 Task 的 context 是独立的）

### 决策 2：Middleware finally 清理 trace_id

**选择：** 在 `RequestTraceMiddleware` 的 `finally` 块中调用 `clear_trace_id()`

**理由：**
- **防御性**：uvicorn 可能复用线程或 context，清理可以防止污染
- **明确边界**：请求结束后显式清理，语义清晰
- **异常安全**：即使请求处理抛出异常，finally 也能保证清理

**备选方案：**
- 不清理：依赖 ContextVar 的自动隔离
- 只在异常时清理：不够防御性

**权衡：**
- ✅ 最安全，任何部署方式都不会出问题
- ⚠️ 每次请求多一次 `clear_trace_id()` 调用（性能影响可忽略）

### 决策 3：TraceIdFilter 自动生成 anonymous fallback

**选择：** `TraceIdFilter.filter()` 检查 trace_id，如果为 None 则生成 `anonymous.{uuid}` 并设置回 context

**理由：**
- **不会崩溃**：即使业务忘记设置 trace_id，日志也能正常输出
- **可追溯**：anonymous 日志仍然有 trace_id，同一调用栈的日志能串起来
- **可发现**：通过 `grep "anonymous\."` 找到所有未设置 trace_id 的地方

**备选方案：**
- 没有 trace_id 时打印警告：日志会很吵，而且每条日志都警告
- 没有 trace_id 时抛异常：太严格，会导致业务崩溃
- 每条日志生成新 ID（不设置回 context）：同一调用栈的日志无法串联

**权衡：**
- ✅ 最宽容，不会因为忘记设置而崩溃
- ✅ 保留追溯能力
- ⚠️ 可能掩盖"忘记设置 trace_id"的问题（但 anonymous 前缀已经足够明显）

### 决策 4：自定义 ColoredFormatter 而非第三方库

**选择：** 自己实现 `ColoredFormatter`，只对 `levelname` 包裹 ANSI 转义码

**理由：**
- **零依赖**：不引入 `colorlog` 等第三方库
- **完全控制**：只渲染 levelname，其它字段保持原样
- **简单**：20 行代码即可实现，维护成本低

**备选方案：**
- `colorlog` 库：功能丰富，但引入额外依赖
- 不实现颜色：开发体验差

**权衡：**
- ✅ 零依赖，简单可控
- ⚠️ 功能单一（但当前需求够用）

### 决策 5：LOG_COLOR 默认值跟随 ENV

**选择：** `LOG_COLOR` 默认值为 `'true' if ENV == 'dev' else 'false'`

**理由：**
- **开发友好**：开发环境自动开启颜色，提升可读性
- **生产安全**：生产环境自动关闭颜色，避免日志收集系统看到 ANSI 转义码
- **可覆盖**：环境变量 `LOG_COLOR` 可以显式覆盖默认值

**备选方案：**
- 全局默认 true：生产环境需要手动关闭，容易忘记
- 全局默认 false：开发环境需要手动开启，体验差

**权衡：**
- ✅ 默认行为符合 80% 场景
- ✅ 可以通过环境变量覆盖

### 决策 6：进程启动时 setup_logging 在 create_app 之前

**选择：** `main.py` 的 `main()` 函数中，先调用 `setup_logging()`，再调用 `create_app()`

**理由：**
- **捕获启动日志**：uvicorn 启动信息、模块导入日志能使用统一格式
- **配置优先**：保证所有后续代码拿到的都是已配置好的 logger

**备选方案：**
- 在 `create_app()` 中调用：启动阶段的日志会用默认格式
- 在第一次打日志时懒初始化：时机不可控，可能导致部分日志格式不一致

**权衡：**
- ✅ 启动顺序明确，所有日志统一
- ⚠️ `main.py` 需要显式调用（但这是合理的进程初始化逻辑）

### 决策 7：trace_id 格式为 {prefix}.{uuid}

**选择：** trace_id 格式为 `{prefix}.{uuid}`，不同场景使用不同前缀（request/task/boot/test/anonymous）

**理由：**
- **可识别**：通过前缀快速识别日志来源（HTTP 请求、后台任务、启动阶段等）
- **可过滤**：`grep "request\."` 快速过滤某类日志
- **统一生成**：`new_id()` 函数统一生成 uuid 部分

**备选方案：**
- 只用 uuid：无法区分来源
- 复杂格式（如包含时间戳、模块名）：过于冗长

**权衡：**
- ✅ 简洁且信息充足
- ✅ 易于解析和过滤

## Risks / Trade-offs

### 风险 1：后台任务忘记设置 trace_id

**风险：** `asyncio.create_task()` 创建的后台任务需要手动设置 trace_id，开发者可能忘记。

**缓解措施：**
- TraceIdFilter 自动生成 `anonymous.{uuid}` fallback，不会崩溃
- `anonymous` 前缀本身就是标记，可以通过 Code Review 发现
- 文档和示例中明确说明后台任务需要手动设置

### 风险 2：重复调用 setup_logging 导致日志重复

**风险：** 如果 `setup_logging()` 被多次调用（如测试、热重载），可能导致 Handler 重复添加，日志打多份。

**缓解措施：**
- `setup_logging()` 中清理 root logger 的旧 Handler（`root.handlers.clear()`）
- 保证幂等性

### 风险 3：第三方库日志太吵

**风险：** uvicorn、sqlalchemy 等第三方库日志可能很吵（如 DEBUG 级别打印每条 SQL）。

**缓解措施：**
- `setup_logging()` 中单独控制第三方库的日志级别
- 例如：`logging.getLogger('uvicorn.access').setLevel(logging.WARNING)`

### 风险 4：颜色在某些终端不支持

**风险：** 某些终端（如 Windows CMD 旧版本）不支持 ANSI 颜色。

**缓解措施：**
- 当前不处理，依赖用户环境（Windows 10+ 已支持）
- 如果以后需要，可以加 `supports_color()` 检测

### Trade-off 1：anonymous fallback 可能掩盖问题

**权衡：** 自动生成 anonymous 日志虽然防止崩溃，但可能让开发者忽略"忘记设置 trace_id"的问题。

**应对：**
- `anonymous` 前缀已经足够明显
- Code Review 时可以搜索 `anonymous` 日志
- 如果以后需要更严格，可以在 dev 环境打 WARNING

### Trade-off 2：不支持结构化日志（JSON）

**权衡：** 当前阶段只实现文本格式日志，不支持 JSON 日志（便于机器解析）。

**应对：**
- 当前需求以人类可读为主（开发环境）
- 如果以后需要接入 ELK/Loki，再实现 JSON Formatter
- 架构已经支持扩展（只需新增 JsonFormatter）

## Migration Plan

### 部署步骤

1. **合并代码**：实现 `core/logging` 模块和 `RequestTraceMiddleware`
2. **配置验证**：确认 `settings.ENV` 和 `settings.LOG_COLOR` 配置正确
3. **启动验证**：启动应用，检查日志格式是否符合预期
4. **请求验证**：发送测试请求，检查 trace_id 是否正常

### 回滚策略

- 如果日志系统有问题，可以：
  1. 注释掉 `main.py` 中的 `setup_logging()` 调用
  2. 注释掉 `RequestTraceMiddleware` 注册
  3. 应用回退到 Python 默认 logging 行为

- 影响范围：
  - 日志格式变化（对业务逻辑无影响）
  - 如果依赖 trace_id 的监控告警，需要更新

### 兼容性

- **向后兼容**：业务代码不需要改动，继续使用 `logging.getLogger(__name__).info(...)` 即可
- **配置兼容**：新增 `LOG_COLOR` 配置项，旧配置不受影响

## Open Questions

暂无待决策问题。设计已经明确。
