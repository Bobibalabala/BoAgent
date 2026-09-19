## Context

当前 `backend/boagent/core/middleware/` 包含全站中间件（`request_trace.py`、`cors.py`、`session.py`）和占位文件（`request_id.py`）。模块未来需要实现自己的审计、权限、限流、监控中间件，但缺乏统一的基础设施。

现状：
- `request_trace.py` 已实现，生成 trace_id 并管理日志上下文
- `request_id.py` 只有注释，功能与 `request_trace.py` 重复
- `cors.py` 和 `session.py` 只有注释，未实现
- 没有模块中间件的基类，各模块需从头实现生命周期管理

约束：
- 继承 Starlette 的 `BaseHTTPMiddleware`
- 遵循后端代码规范（类型标注、简洁实现）
- 保持向后兼容（不影响现有 `request_trace.py`）

## Goals / Non-Goals

**Goals:**
- 提供统一的模块中间件基类体系，减少模块开发者重复代码
- 支持四类典型场景：审计、权限、限流、监控
- 完善全站中间件（cors、session），补全占位实现
- 清理冗余文件（`request_id.py`）

**Non-Goals:**
- 不改变现有 `request_trace.py` 的实现
- 不强制模块使用这些基类（可选继承）
- 不实现具体的模块中间件（如 `AgentsAuditMiddleware`），只提供基类
- 不改变中间件注册方式或执行顺序

## Decisions

### Decision 1: 三层继承结构

**选择**：`BaseHTTPMiddleware` → `ModuleMiddlewareBase` → 类型基类（Audit/Permission/RateLimit/Metrics） → 模块具体实现

**理由**：
- 第一层（ModuleMiddlewareBase）：所有模块中间件的共同基础，提供生命周期钩子（before/after/cleanup/on_error）
- 第二层（类型基类）：针对特定场景（审计、权限等）预设逻辑，子类只需实现具体策略方法
- 第三层（模块实现）：模块开发者继承类型基类，实现策略方法（如 `collect_audit_data`）

**备选方案**：
- 方案 A：只提供 `ModuleMiddlewareBase`，不分类型 → 被拒绝，因为审计、权限、限流有明确的共性模式，不分类会让模块开发者重复实现
- 方案 B：每个类型独立，不继承通用基类 → 被拒绝，因为生命周期管理（try/finally、cleanup）是所有中间件的共性

### Decision 2: 删除 request_id.py

**选择**：删除 `request_id.py`，统一用 `request_trace.py` 的 trace_id

**理由**：
- `request_trace.py` 已实现 trace_id 生成（`request.{uuid}`）
- `request_id.py` 只有注释，功能重复
- 避免两个概念混淆（request_id vs trace_id）

**备选方案**：
- 方案 A：保留两个，request_id 从 header 透传，trace_id 本地生成 → 被拒绝，因为当前没有链路追踪需求，过度设计

### Decision 3: cors.py 使用 Starlette 的 CORSMiddleware

**选择**：`cors.py` 不自己实现，而是提供工厂函数返回配置好的 `CORSMiddleware`

**理由**：
- Starlette 的 `CORSMiddleware` 已经很完善，不需要重复造轮
- 只需从 Settings 读取配置（`cors_origins`）并传给 Starlette

**实现**：
```python
from starlette.middleware.cors import CORSMiddleware
from boagent.core.config import settings

def get_cors_middleware():
    return CORSMiddleware(
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
```

### Decision 4: session.py 依赖 UoW 实现

**选择**：`session.py` 中间件从 `core.db` 导入 `UnitOfWork`，在请求开始时创建，结束时 commit/rollback

**理由**：
- 一次 HTTP 请求对应一个数据库事务
- 中间件管理 UoW 生命周期，业务代码从 `request.state.uow` 获取

**前置条件**：需要 `core/db` 模块已实现 UoW（当前未实现）

**实现**：
```python
class SessionMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        with UnitOfWork() as uow:
            request.state.uow = uow
            try:
                response = await call_next(request)
                uow.commit()
                return response
            except Exception:
                uow.rollback()
                raise
```

### Decision 5: 基类的抽象方法用 NotImplementedError

**选择**：类型基类的策略方法（如 `collect_audit_data`、`check_permission`）抛出 `NotImplementedError`，不用 `abc.ABC`

**理由**：
- 符合后端代码规范（简洁，不过度抽象）
- 子类忘记实现时运行时会报错，足够明确
- 避免引入 `abc` 模块的额外复杂度

### Decision 6: 限流实现暂时占位

**选择**：`RateLimitMiddlewareBase.check_rate_limit` 暂时返回 `True`，TODO 标注未来对接 Redis

**理由**：
- 限流需要依赖 Redis 或其他存储，当前基础设施未就绪
- 先提供接口框架，未来模块需要时再补全

## Risks / Trade-offs

### 风险 1: UoW 未实现，session.py 无法测试
**缓解**：session.py 先实现代码结构，标注 TODO，等 `core/db` 模块实现后再集成测试。main.py 暂不注册此中间件。

### 风险 2: 限流基类无实际限流逻辑
**缓解**：文档明确说明 `check_rate_limit` 需要未来对接 Redis，当前返回 `True`（不限流）。模块开发者可覆盖此方法实现自己的限流逻辑。

### 风险 3: 删除 request_id.py 可能破坏依赖
**缓解**：实施前 grep 全仓库是否有 `from boagent.core.middleware import request_id` 或 `RequestIdMiddleware`，确认无引用后再删除。

### 权衡 1: 类型基类增加了学习成本
模块开发者需要理解四种基类的区别和使用场景。
**接受**：相比重复实现生命周期管理，继承基类的学习成本可接受。文档会提供清晰的示例。

### 权衡 2: 三层继承可能过度设计
如果只有 1-2 个模块使用，三层继承显得复杂。
**接受**：架构设计需要前瞻性，未来会有多个模块（agents、workflows、admin 等）需要审计、限流，统一基类可减少长期维护成本。

## Migration Plan

### 实施步骤

1. **创建 `base.py`**
   - 实现 `ModuleMiddlewareBase` 和四个类型基类
   - 类型标注完整，docstring 说明用法

2. **更新 `__init__.py`**
   - 导出所有基类：`from .base import ModuleMiddlewareBase, AuditMiddlewareBase, ...`

3. **删除 `request_id.py`**
   - 执行前 grep 检查无引用

4. **完善 `cors.py`**
   - 实现 `get_cors_middleware` 工厂函数
   - 前置条件：`settings.cors_origins` 配置项存在

5. **完善 `session.py`**
   - 实现 `SessionMiddleware` 类
   - 标注 TODO：依赖 `core.db.UnitOfWork`
   - main.py 暂不注册

6. **更新文档**
   - `middleware.md` 已同步（前期已完成）

### 回滚策略

- 如果基类设计有问题，模块开发者可直接继承 `BaseHTTPMiddleware`，不影响现有功能
- `request_id.py` 删除前先 commit，需要时可从 git 恢复
- `cors.py` 和 `session.py` 在 main.py 未注册前不会影响运行时

## Open Questions

1. **Settings 是否已有 `cors_origins` 配置？**
   - 需要检查 `core/config.py`，如果没有需要添加

2. **core/db 模块的 UoW 何时实现？**
   - session.py 依赖此模块，需要确认优先级

3. **是否需要为基类编写单元测试？**
   - 基类是抽象的，难以直接测试
   - 建议在第一个模块中间件（如 `AgentsAuditMiddleware`）实现时，通过集成测试验证基类行为
