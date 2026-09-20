## Why

当前 `core/db` 模块仅有设计文档（`db.md`），但代码实现为空（只有注释）。同时数据库操作规范只在 `db.md` 中，开发人员主要参考的 `.cursor/rules/backend.mdc` 和 `CLAUDE.md` 中缺少这些规范。需要完成 `core/db` 模块的实现（DatabaseManager、UnitOfWork、BaseRepository），并将数据库操作规范同步到开发规则文件中，确保后续模块开发有基础设施支持且操作规范可控。

## What Changes

- **实现 core/db 模块**
  - `session.py` - 实现 `DatabaseManager` 类（引擎、连接池、Session 工厂管理）
  - `unit_of_work.py` - 实现 `UnitOfWork` 类（事务边界管理）
  - `repository.py` - 实现 `BaseRepository` 基类（标准 CRUD 操作）
  - `__init__.py` - 导出公共接口
  
- **更新开发规范文档**
  - `.cursor/rules/backend.mdc` - 添加"数据库操作"章节（BaseRepository 使用、允许/禁止操作、多表操作策略、仓储职责）
  - `CLAUDE.md` - 添加数据库操作提示（指向详细规范位置）
  - 确保 `db.md`、`backend.mdc`、`CLAUDE.md` 规范一致

- **初始化集成**
  - `main.py` - 添加 DatabaseManager 的 startup/shutdown 钩子

## Capabilities

### New Capabilities
- `database-manager`: 数据库引擎和连接池管理，支持 SQLite/MySQL 自动识别和配置
- `unit-of-work`: 事务边界管理，请求级 Session 生命周期控制
- `base-repository`: 标准仓储基类，提供规范化的 CRUD 操作
- `database-operation-rules`: 数据库操作开发规范，包括仓储使用、多表操作策略、操作约束

### Modified Capabilities
<!-- 无现有能力的需求变更，都是新增实现 -->

## Impact

**新增文件：**
- `backend/boagent/core/db/session.py` - DatabaseManager 实现
- `backend/boagent/core/db/unit_of_work.py` - UnitOfWork 实现
- `backend/boagent/core/db/repository.py` - BaseRepository 实现

**修改文件：**
- `backend/boagent/core/db/__init__.py` - 导出接口
- `backend/boagent/main.py` - 添加数据库初始化钩子
- `.cursor/rules/backend.mdc` - 添加数据库操作规范章节
- `CLAUDE.md` - 添加数据库操作提示

**依赖：**
- SQLAlchemy 2.0（已在 pyproject.toml）
- 需要配置 `settings.database_url`

**影响范围：**
- 所有后续模块开发都将依赖此基础设施
- 所有仓储层实现将继承 `BaseRepository`
- 所有应用服务层将使用 `UnitOfWork` 管理事务
