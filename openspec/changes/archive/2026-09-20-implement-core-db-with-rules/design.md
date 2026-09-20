## Context

当前项目处于初始阶段，`core/db` 模块已有完整的设计文档（`db.md`），明确了职责边界和接口规范，但代码实现为空（只有 docstring）。同时，数据库操作规范完整记录在 `db.md` 中，但开发人员实际工作时主要参考的 `.cursor/rules/backend.mdc` 和 `CLAUDE.md` 中缺少这些规范。

技术栈：
- SQLAlchemy 2.0（已在 pyproject.toml）
- FastAPI + Uvicorn
- MySQL 8 生产环境，SQLite 测试环境
- Python 3.12

设计已在探索阶段确定（探讨了 Session、UoW、连接池概念，以及多表操作策略），现在需要实现。

## Goals / Non-Goals

**Goals:**
- 实现 `DatabaseManager` 类（单例、懒加载、自动识别数据库类型、连接池管理）
- 实现 `UnitOfWork` 类（上下文管理器、自动提交/回滚、确保 Session 关闭）
- 实现 `BaseRepository` 基类（泛型设计、标准 CRUD、不调用 commit）
- **实现异步版本**（`AsyncDatabaseManager`、`AsyncUnitOfWork`、`AsyncBaseRepository`）
- 在 `.cursor/rules/backend.mdc` 添加完整的数据库操作规范章节
- 在 `CLAUDE.md` 添加数据库操作提示
- 在 `main.py` 集成 DatabaseManager 生命周期钩子
- 保持三处规范文档一致（`db.md`、`backend.mdc`、`CLAUDE.md`）

**Non-Goals:**
- 不实现中间件（`core/middleware/session.py` 已有框架，后续单独实现）
- 不实现具体的业务仓储（各模块自己实现）
- 不实现 Alembic 迁移脚本（已有 `alembic/` 目录）
- 不添加性能监控或连接池指标（初期不需要）
- 不重构现有代码（目前没有使用数据库的代码）

## Decisions

### 决策 1: 使用类封装而非函数

**选择**: `DatabaseManager` 使用类，而不是模块级函数

**理由**:
- 用户在探索阶段明确表示"想用类的形式，类比较清晰不分散"
- 便于将来扩展（如支持多数据库实例）
- 状态封装更清晰（engine、session_factory 作为实例属性）
- 测试时可以创建独立实例

**替代方案**:
- 模块级函数 + 全局变量 → ❌ 用户已明确拒绝

### 决策 2: 单例模式实现

**选择**: 类变量 `_instance` + `get_instance()` 类方法

**理由**:
- 简单直接，Python 标准单例实现
- 线程安全（模块导入天然线程安全）
- 懒加载，只有调用时才创建

**替代方案**:
- 装饰器实现 → 过于复杂，不够直观
- 模块级单例 → 已在决策 1 中拒绝

### 决策 3: 显式 startup/shutdown

**选择**: 不在 `get_instance()` 时自动创建引擎，而是要求显式调用 `startup()`

**理由**:
- 初始化时机明确（在 `main.py` 的 startup 事件）
- 便于测试（可以控制何时初始化）
- 错误处理更清晰（启动失败不会影响模块导入）

**替代方案**:
- 懒加载引擎（首次 `create_session()` 时创建）→ ❌ 初始化时机不可控

### 决策 4: 同时实现同步和异步版本

**选择**: 提供同步和异步两套实现，共存

**理由**:
- FastAPI 是异步框架，异步数据库操作不会阻塞事件循环
- 同步版本在线程池执行，高并发时可能成为瓶颈
- SQLAlchemy 2.0 同时支持同步和异步 Session
- 两套实现可以共存，根据场景选择

**实现方案**:
- 同步：`DatabaseManager`、`UnitOfWork`、`BaseRepository`
- 异步：`AsyncDatabaseManager`、`AsyncUnitOfWork`、`AsyncBaseRepository`
- 都从 `__init__.py` 导出，使用者根据需要选择

**使用场景**:
- 同步：测试脚本、队列任务、简单场景
- 异步：FastAPI endpoint、高并发场景（推荐）

### 决策 5: BaseRepository 的 flush 时机

**选择**: `save()` 方法内调用 `session.flush()`

**理由**:
- 确保生成的 ID 立即可用（如 AUTO_INCREMENT）
- 在 UnitOfWork 退出前执行 SQL
- 符合"过程中执行 SQL，commit 只是确认事务"的理解

**示例**:
```python
agent = Agent(name="test")
agent = repo.save(agent)  # flush 后
print(agent.id)  # 已经有值
```

### 决策 6: 规范文档的详细程度

**选择**: `backend.mdc` 包含完整规范，`CLAUDE.md` 只包含提示和引用

**理由**:
- `backend.mdc` 是后端开发的主要规则文件
- `CLAUDE.md` 是总体项目指引，不宜过长
- 避免多处维护相同长文档

**结构**:
```markdown
# backend.mdc
## 数据库操作
### BaseRepository 使用
### 允许的操作
### 禁止的操作
### 多表操作策略
...

# CLAUDE.md
## 代码规范
涉及数据库操作时，必须遵守规范。详见：
- `.cursor/rules/backend.mdc` - 数据库操作章节
- `backend/boagent/core/db/db.md` - 设计文档
```

### 决策 7: 规范同步机制

**选择**: 手动同步，在 `CLAUDE.md` 文档章节提示"改一处必须改三处"

**理由**:
- 规范不会频繁变化
- 自动同步工具开发成本高
- 项目已有类似约定（CLAUDE.md / AGENTS.md / boagent.mdc 同步）

## Risks / Trade-offs

### 风险 1: 三处规范不同步

**风险**: 修改 `db.md` 后忘记同步到 `backend.mdc` 和 `CLAUDE.md`

**缓解**:
- 在 `CLAUDE.md` 的"文档"章节明确标注同步要求
- 代码审查时检查数据库规范相关修改是否同步
- 本次实现时同时更新三处，建立一致性基线

### 风险 2: DatabaseManager 未 startup 就使用

**风险**: 忘记在 `main.py` 调用 `startup()`，导致运行时错误

**缓解**:
- `get_engine()` 和 `create_session()` 在引擎未初始化时抛出 `RuntimeError`
- 错误信息明确提示"未调用 startup()"
- 单元测试覆盖此场景

### 风险 3: UnitOfWork 异常处理遗漏

**风险**: `__exit__` 中的异常处理不当，导致连接泄漏

**缓解**:
- 使用 `try/finally` 确保 `session.close()` 一定执行
- 单元测试覆盖异常场景
- 参考 SQLAlchemy 官方文档的最佳实践

### 风险 4: BaseRepository 被误用

**风险**: 开发者在 BaseRepository 子类中调用 `commit()`

**缓解**:
- 规范文档明确禁止
- 代码审查时检查
- 后续可以考虑添加 linter 规则（非本次范围）

### Trade-off: 类封装 vs 简单性

**Trade-off**: 使用类增加了一些代码量，但换来更好的组织和扩展性

**选择理由**:
- 用户明确偏好类封装
- 项目初期，为将来扩展留有余地
- 代码量增加不多（~150 行 vs ~80 行）

### Trade-off: 显式 startup vs 懒加载

**Trade-off**: 要求显式调用 `startup()` 增加使用步骤，但让初始化时机可控

**选择理由**:
- 数据库初始化失败应该快速失败，不应该延迟到第一次使用
- 便于在启动时预热连接池
- 测试时可以控制初始化时机

## Migration Plan

**实施步骤**:
1. 实现 `session.py` - DatabaseManager 类
2. 实现 `unit_of_work.py` - UnitOfWork 类
3. 实现 `repository.py` - BaseRepository 基类
4. 更新 `__init__.py` - 导出公共接口
5. 更新 `main.py` - 添加 startup/shutdown 钩子
6. 更新 `.cursor/rules/backend.mdc` - 添加数据库操作章节
7. 更新 `CLAUDE.md` - 添加数据库操作提示和同步约定
8. 运行导入检查脚本验证

**验证方式**:
- 运行 `python3 scripts/check_imports.py` - 无导入错误
- 启动应用 - DatabaseManager 初始化成功
- AI 助手能正确引用规范

**回滚策略**:
- 代码实现：恢复文件到只有 docstring 状态
- 文档更新：删除新增章节
- 不影响现有功能（目前无数据库使用代码）

## Open Questions

无待决问题。设计已在探索阶段确定，实施方案明确。
