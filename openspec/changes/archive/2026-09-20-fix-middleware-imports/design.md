## Context

`backend/boagent/core/middleware/base.py` 包含模块中间件基类体系，提供了 5 个基类供模块级中间件继承。当前代码中存在 4 处导入错误：
1. 两处导入不存在的模块 `boagent.core.http.errors`（实际模块名是 `exceptions`）
2. 两处导入不存在的函数 `get_logger`（`boagent.core.logging` 只导出 `setup_logging`, `set_trace_id`, `get_trace_id`, `clear_trace_id`）
3. 两处 `AppError` 参数调用错误（缺少必需的 `status` 参数）

这些错误会在 `PermissionMiddlewareBase`、`RateLimitMiddlewareBase`、`AuditMiddlewareBase`、`MetricsMiddlewareBase` 实际执行时触发运行时异常。

## Goals / Non-Goals

**Goals:**
- 修复所有导入错误，使中间件基类能够正常运行
- 提供自动化检查工具，防止未来出现类似导入错误
- 保持代码向后兼容，不改变任何接口

**Non-Goals:**
- 不重构中间件基类的设计或架构
- 不添加新的中间件功能
- 不修改 logging 模块以添加 `get_logger` 函数（使用标准库是正确做法）

## Decisions

### Decision 1: 使用标准库 logging 而非自定义 get_logger

**选择：** 使用 `import logging` + `logging.getLogger(__name__)`

**理由：**
- `boagent.core.logging` 是专门设计用于 trace_id 管理的，不是通用日志获取工具
- Python 标准库的 `logging.getLogger()` 是获取 logger 的标准做法
- 避免在 `core.logging` 中添加不必要的封装函数

**备选方案：**
- 在 `core.logging` 中添加 `get_logger` 函数 → 不必要的封装，违反最小接口原则
- 使用 `print()` → 不专业，无法控制日志级别

### Decision 2: AppError 使用正确的 HTTP 状态码映射

**选择：**
- 权限错误：`status=403, code=40300`
- 限流错误：`status=429, code=42900`

**理由：**
- `AppError` 的签名是 `(status: int, code: int, message: str)`
- `status` 是 HTTP 状态码，`code` 是业务错误码
- 按照约定，业务错误码的百位与 HTTP 状态码对齐（403xx, 429xx）

### Decision 3: 检查脚本使用 AST 静态分析

**选择：** 使用 `ast.parse()` 分析 Python 代码，配合 `importlib.import_module()` 验证

**理由：**
- AST 可以准确解析导入语句而不执行代码
- `importlib` 可以实际验证模块和名称是否存在
- 比正则表达式更准确，比执行代码更安全

**备选方案：**
- 使用 `ruff` 或 `mypy` → 需要额外依赖和配置，对于这个简单场景过重
- 正则表达式 → 不够准确，无法处理复杂的导入语句

### Decision 4: 检查脚本只检查 boagent 内部模块

**选择：** 跳过标准库和第三方库的导入检查

**理由：**
- 标准库和第三方库已经过充分测试
- 避免误报（如开发环境缺少某些可选依赖）
- 聚焦于项目内部的导入错误

## Risks / Trade-offs

**Risk 1: 检查脚本依赖实际导入模块**
- 如果某个模块的 `__init__.py` 在导入时有副作用（如需要环境变量），检查可能失败
- **Mitigation:** 脚本已经用 try-except 捕获异常并归类为警告而非错误

**Risk 2: 修改可能影响现有使用这些基类的代码**
- 如果有代码已经继承了这些基类并实际调用了错误的导入
- **Mitigation:** 这些错误代码本身就无法运行，修复后反而能正常工作

**Risk 3: 检查脚本的已知错误模式需要手动维护**
- 当出现新的常见错误模式时，需要手动添加到 `known_patterns` 字典
- **Mitigation:** 这是可接受的维护成本，且可以逐步积累常见错误模式
