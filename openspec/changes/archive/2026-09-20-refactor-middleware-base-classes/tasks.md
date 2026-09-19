## 1. 前置检查

- [x] 1.1 检查 `core/config.py` 是否有 `cors_origins` 配置项，如无则添加
- [x] 1.2 Grep 全仓库检查是否有引用 `request_id.py` 或 `RequestIdMiddleware`
- [x] 1.3 确认 `core/db` 模块的 UoW 实现状态

## 2. 创建模块中间件基类

- [x] 2.1 创建 `backend/boagent/core/middleware/base.py` 文件
- [x] 2.2 实现 `ModuleMiddlewareBase` 类（生命周期钩子：before_request、after_response、on_error、cleanup）
- [x] 2.3 实现 `AuditMiddlewareBase` 类（包含 audit_start 时间记录和 collect_audit_data 抽象方法）
- [x] 2.4 实现 `PermissionMiddlewareBase` 类（包含 check_permission 抽象方法）
- [x] 2.5 实现 `RateLimitMiddlewareBase` 类（包含 get_rate_limit_key、get_rate_limit、check_rate_limit 方法）
- [x] 2.6 实现 `MetricsMiddlewareBase` 类（包含 metrics_start 时间记录和 get_metric_tags 抽象方法）
- [x] 2.7 为所有类添加完整的类型标注和 docstring

## 3. 更新导出

- [x] 3.1 更新 `backend/boagent/core/middleware/__init__.py`，导出所有基类
- [x] 3.2 确保导出语句格式正确（`from .base import ...`）

## 4. 删除冗余文件

- [x] 4.1 删除 `backend/boagent/core/middleware/request_id.py`
- [x] 4.2 检查 `middleware.md` 中是否还有 request_id 相关描述（已在前期更新，此步骤验证）

## 5. 完善 cors.py

- [x] 5.1 实现 `backend/boagent/core/middleware/cors.py` 中的 `get_cors_middleware` 工厂函数
- [x] 5.2 从 `boagent.core.config.settings` 导入配置
- [x] 5.3 返回配置好的 Starlette `CORSMiddleware` 实例

## 6. 完善 session.py

- [x] 6.1 实现 `backend/boagent/core/middleware/session.py` 中的 `SessionMiddleware` 类
- [x] 6.2 添加 `dispatch` 方法，管理 UoW 的创建、commit、rollback
- [x] 6.3 标注 TODO 说明依赖 `core.db.UnitOfWork`（如 UoW 未实现）
- [x] 6.4 添加类型标注和 docstring

## 7. 验证与文档

- [x] 7.1 检查所有新增文件的类型标注是否完整
- [x] 7.2 检查 `middleware.md` 文档与实现是否一致
- [x] 7.3 验证导入路径：`from boagent.core.middleware import ModuleMiddlewareBase` 可正常工作
- [x] 7.4 确认 `main.py` 中没有引用已删除的 `request_id.py`
