## Context

当前 `core/` 下有两个管理外部依赖的目录：
- `db/` - 关系数据库（PostgreSQL/SQLite），包含 DatabaseManager、Session、UnitOfWork
- `clients/` - Redis 和 S3，但目前只有占位符代码（一行注释）

随着 BoAgent 作为 Agent 平台的发展，需要引入更多基础设施：
- 向量数据库（Milvus）用于 Agent 长期记忆
- 图数据库（NebulaGraph）用于知识图谱
- 全文搜索（Elasticsearch）用于技能/工具索引

当前结构的问题：
1. `db` 和 `clients` 职责边界不清晰（都是数据持久化基础设施）
2. 缺乏统一的抽象模式，每个新基础设施可能重复造轮子
3. 命名不一致（为什么 PostgreSQL 是 `db/`，Redis 就是 `clients/`？）

## Goals / Non-Goals

**Goals:**
- 统一基础设施层的组织方式，按数据特征分类（关系型、缓存型、向量型等）
- 为每种基础设施类型建立统一的抽象模式（抽象基类 + 具体实现 + 内存实现）
- 保持现有 `database/`（原 `db/`）的 API 不变，确保平滑迁移
- 为新增的基础设施类型提供基础设计文档和接口定义，但不强制立即实现
- 更新所有相关文档和导入路径，保持项目约定的一致性

**Non-Goals:**
- 完整实现所有新增基础设施的具体功能（vector/graph/search 只提供基础设计）
- 改变 `database/` 的内部实现逻辑（DatabaseManager、UnitOfWork 等保持不变）
- 引入新的第三方依赖库（Milvus、Elasticsearch SDK 等在后续具体实现时再引入）
- 修改业务模块的逻辑（只更新导入路径）

## Decisions

### 决策 1: 使用 `infra/` 而不是 `clients/`

**选择**: 将目录重命名为 `core/infra/`

**理由**:
- "infra" 更准确地表达"基础设施层"的语义，涵盖所有外部依赖
- "clients" 只强调了客户端角色，但这些模块还包括连接池、事务管理等
- 与行业惯例一致（Infrastructure Layer 是常见的架构术语）

**替代方案**:
- 保持 `clients/` 并把 `db/` 也改名为 `clients/database/` - 但 "clients" 语义较窄
- 使用 `persistence/` - 但不能涵盖缓存（缓存是临时的，不是持久化）

### 决策 2: 按数据特征分类，而不是按技术栈

**选择**: `infra/cache/`, `infra/vector/` 等，而不是 `infra/redis/`, `infra/milvus/`

**理由**:
- 抽象层次更高，便于切换实现（从 Redis 切换到 Memcached 不需要改目录）
- 业务代码依赖能力（"我需要缓存"），而不是具体技术（"我需要 Redis"）
- 便于提供多种实现（生产用 Redis，测试用 MemoryCache）

**替代方案**:
- 按具体技术命名 - 更直接，但耦合具体实现，不利于扩展

### 决策 3: 每种基础设施遵循统一的三层结构

**选择**: 
```
infra/<type>/
  ├── base.py       # 抽象基类
  ├── <impl>.py     # 生产实现（如 redis.py, milvus.py）
  ├── memory.py     # 内存实现（测试用）
  └── __init__.py   # 工厂函数 get_<type>_store()
```

**理由**:
- 统一的结构降低认知负担，新增基础设施时有清晰的模板可循
- 抽象基类定义契约，业务代码依赖接口而非实现
- 内存实现让单元测试无需外部依赖，提升测试速度
- 工厂函数根据配置返回实例，支持多环境（开发/测试/生产）

**替代方案**:
- 不强制统一结构，每个基础设施自己决定 - 灵活但混乱，难以维护

### 决策 4: 保持 `database/` API 向后兼容

**选择**: 移动 `core/db/*` 到 `core/infra/database/*`，但保持所有类名、方法签名不变

**理由**:
- `database/` 已经被多个模块使用（中间件、仓储层）
- 只改导入路径，不改 API，降低迁移风险
- 如果需要重构内部实现，应该是独立的变更

**替代方案**:
- 趁机重构 DatabaseManager 的 API - 风险太大，与本次重构目标无关

### 决策 5: 新增基础设施只提供基础设计，不完整实现

**选择**: `vector/`, `graph/`, `search/` 只创建基础设计文档和抽象基类，具体实现标记为 TODO

**理由**:
- 避免 scope creep（范围蔓延），本次变更聚焦于"重组结构"
- 这些基础设施的具体需求尚未明确（比如向量数据库需要支持哪些操作）
- 提供接口定义后，后续可以并行开发各个子模块

**替代方案**:
- 一次性实现所有基础设施 - 工作量巨大，且可能需求不清晰

### 决策 6: 配置统一在 `settings.py` 中管理

**选择**: 所有基础设施的连接配置集中在 `core/config/settings.py`

**理由**:
- 已有的 `database_url`, `redis_url`, `s3_*` 都在 settings 中
- 进程级配置，启动时加载，简单直接
- 便于环境管理（通过 `.env` 文件）

**注意**: 如果未来需要支持"每个 Agent 用不同的 API key"，那是业务层的事（存在数据库中），不影响 `infra/` 层的进程级连接

## Risks / Trade-offs

### 风险 1: 导入路径变更可能遗漏

**风险**: 全局搜索替换时可能遗漏某些导入，导致运行时错误

**缓解**: 
- 使用 `scripts/check_imports.py` 在迁移后检查所有导入
- 分步提交，先移动代码，再更新导入，最后删除旧目录
- 运行现有测试套件，确保没有遗漏

### 风险 2: 新增基础设施的接口设计可能不合理

**风险**: 现在设计的 `BaseVectorStore` 等抽象基类可能不满足未来的具体需求

**缓解**:
- 参考 LangChain 等成熟框架的接口设计
- 接口设计保持最小化，只定义核心操作（CRUD），高级功能后续扩展
- 抽象基类允许后续修改（业务代码依赖接口，修改不会破坏已有代码）

### Trade-off 1: 统一结构 vs 灵活性

**选择**: 强制统一的三层结构（base/impl/memory）

**代价**: 某些基础设施可能不需要内存实现，但仍要遵循结构

**判断**: 一致性 > 灵活性。统一结构的长期收益（易维护、易理解）大于短期的模板代码开销

### Trade-off 2: 分步实现 vs 一次到位

**选择**: 本次只重组结构和提供基础设计，不完整实现新基础设施

**代价**: 后续需要多次变更才能完成所有基础设施

**判断**: 降低风险优先。大型重构分步进行，每步可验证，避免一次改动过多导致难以回滚

## Migration Plan

### 阶段 1: 创建新结构（不破坏现有代码）

1. 创建 `core/infra/` 目录及所有子目录
2. 复制（不移动）`core/db/*` 到 `core/infra/database/*`
3. 复制 `core/clients/*` 到对应的 `core/infra/cache/` 和 `core/infra/storage/`
4. 在 `core/infra/database/__init__.py` 中保持所有原有的导出

### 阶段 2: 更新导入路径

1. 全局搜索替换：
   - `from core.db` → `from core.infra.database`
   - `from core.clients.redis` → `from core.infra.cache.redis`
   - `from core.clients.s3` → `from core.infra.storage.s3`
2. 运行 `python3 scripts/check_imports.py` 验证
3. 运行现有测试套件

### 阶段 3: 删除旧目录

1. 确认所有测试通过
2. 删除 `core/db/`
3. 删除 `core/clients/`

### 阶段 4: 更新文档

1. 更新 `docs/architecture.md` 的目录结构
2. 更新 `.cursor/rules/backend.mdc` 的导入示例
3. 更新 `CLAUDE.md` 和 `AGENTS.md`
4. 创建 `core/infra/infra.md` 整体设计文档

### 回滚策略

如果发现问题需要回滚：
1. 恢复 `core/db/` 和 `core/clients/` 目录（从 git）
2. 回滚导入路径的变更
3. 删除 `core/infra/`

由于是纯重构（不改逻辑），回滚风险较低。

## Open Questions

1. **Redis 的多实例支持**: 当前设计是单例，如果未来需要多个 Redis 实例（如分离缓存和消息队列），如何扩展？
   - 可能方案：工厂函数支持 `get_cache_store(instance="cache")` 参数

2. **向量数据库的 Embedding 模型**: `BaseVectorStore.insert()` 接受 embeddings，但谁负责生成 embedding？
   - 可能方案：调用方负责（业务逻辑），`infra/vector` 只管存储和检索

3. **图数据库的查询语言**: NebulaGraph 用 nGQL，Neo4j 用 Cypher，抽象基类应该暴露什么级别的接口？
   - 可能方案：提供原始查询方法 `execute_query(query: str)`，高级封装在业务层

这些问题不阻塞当前重构，可以在后续具体实现时解决。
