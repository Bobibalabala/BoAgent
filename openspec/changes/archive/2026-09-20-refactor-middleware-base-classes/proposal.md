## Why

当前中间件设计混合了全站逻辑（trace_id、CORS、Session）和模块专用逻辑（审计、限流、权限），缺乏统一的模块中间件基类。各模块未来需要实现自己的审计、限流、权限时，会重复相似的生命周期管理和错误处理代码。通过引入模块中间件基类体系，为模块提供可继承的基础设施，减少重复代码，统一模块中间件的开发模式。

## What Changes

- **新增** `core/middleware/base.py`：提供 5 个模块中间件基类
  - `ModuleMiddlewareBase`（通用基类，生命周期钩子）
  - `AuditMiddlewareBase`（审计基类）
  - `PermissionMiddlewareBase`（权限基类）
  - `RateLimitMiddlewareBase`（限流基类）
  - `MetricsMiddlewareBase`（监控基类）
- **删除** `core/middleware/request_id.py`：功能已被 `request_trace.py` 替代
- **完善** `core/middleware/cors.py`：补全 CORS 中间件实现，从 Settings 读取配置
- **完善** `core/middleware/session.py`：补全 Session/UoW 中间件实现，支持事务管理
- **更新** `core/middleware/middleware.md`：文档已同步新的架构设计
- **更新** `core/middleware/__init__.py`：导出新的基类

## Capabilities

### New Capabilities
- `module-middleware-base`：模块中间件基类体系，支持审计、权限、限流、监控四类场景

### Modified Capabilities

## Impact

**影响范围**：
- `backend/boagent/core/middleware/` - 新增 `base.py`，删除 `request_id.py`，完善 `cors.py` 和 `session.py`
- `backend/boagent/main.py` - 可能需要调整中间件注册（移除 request_id 相关引用）
- 未来模块开发 - 模块开发者可从 `base.py` 继承实现自己的审计、权限、限流、监控中间件

**破坏性变更**：
- 删除 `request_id.py` 可能影响依赖它的代码（需检查是否有导入）
