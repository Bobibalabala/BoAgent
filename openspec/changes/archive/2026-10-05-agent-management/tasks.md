## 1. 设计文档与数据库基础确认

- [x] 1.1 对照现有 `boagent.core.infra.database` 的 DatabaseManager、UnitOfWork、BaseRepository 和请求 Session 使用方式，确认 Agent 模块只复用共享事务基础设施
- [x] 1.2 若通用数据库层缺少本模块必需的最小分页能力，先在 `core/infra/database` 增加同步/异步通用实现及测试；否则不改 core 数据库 API
- [x] 1.3 创建 `docs/modules/agents/tables.md` 和 `docs/modules/agents/api.md`，记录本变更确定的表字段、状态语义、请求体和响应体

## 2. Agent 数据层

- [x] 2.1 创建 `backend/boagent/modules/agents/` 模块目录和所需分层文件，遵循模块依赖方向与绝对导入规则
- [x] 2.2 实现 `boagent_agents` ORM 映射，包含 owner、编辑态配置 JSON、资源 ID 列表、状态和软删除时间字段
- [x] 2.3 添加 Alembic 迁移并在迁移环境显式导入 Agent ORM
- [x] 2.4 实现继承共享 `BaseRepository` 的 AgentRepository，提供按 owner/管理员范围、软删除、状态、关键字、分页和名称排序的异步查询
- [x] 2.5 为 AgentRepository 编写 SQLite 测试，覆盖列表筛选、模糊搜索、默认排序、分页和软删除排除

## 3. Agent 应用服务

- [x] 3.1 实现 Agent schema 校验，限制状态值、JSON 对象结构、资源 ID 列表类型、名称/描述长度和可编辑字段
- [x] 3.2 实现创建用例，强制新记录使用当前用户 owner 和 `draft` 状态，初始化 JSON 默认值和时间戳
- [x] 3.3 实现列表和详情用例，应用普通用户 owner 隔离、管理员全量范围和默认非归档/非删除过滤
- [x] 3.4 实现更新用例，支持部分更新、刷新 `updated_at`，并将任何编辑后的状态重置为 `draft`
- [x] 3.5 实现归档和软删除用例，保证不物理删除并更新 `updated_at`
- [x] 3.6 实现复制用例，生成新 ID、当前用户 owner、`draft` 状态、`-复制版` 名称并复制全部编辑态配置与资源 ID 列表
- [x] 3.7 为 Service 编写正常路径、无权限、资源不存在、非法配置和状态重置测试

## 4. Agent HTTP API

- [x] 4.1 实现依赖装配、鉴权和管理员权限识别，使用请求级 UnitOfWork 的 AsyncSession 注入 Service
- [x] 4.2 实现 `GET/POST /api/v1/agents`、`GET/PATCH/DELETE /api/v1/agents/{agent_id}` 路由和统一响应
- [x] 4.3 实现 `POST /api/v1/agents/{agent_id}/duplicate` 和 `/archive` 动作路由，不实现 publish 或分享路由
- [x] 4.4 在应用入口注册 Agent router，并确保普通用户和管理员路由行为符合统一鉴权约定
- [x] 4.5 编写 API 测试，覆盖创建、查询、更新、复制、归档、软删除、分页搜索、权限拒绝和参数校验失败

## 5. 检查与收尾

- [x] 5.1 运行 Agent 模块测试和后端非集成测试，修复失败用例
- [x] 5.2 运行 `backend/.venv/bin/python scripts/check_imports.py`，确保绝对导入、模块存在性和语法检查通过
- [x] 5.3 对照 `proposal.md`、`design.md`、规格和模块文档检查本次没有实现发布态、执行态或分享功能
