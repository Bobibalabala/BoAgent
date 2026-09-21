## Why

当前 `core/db` 和 `core/clients` 分开管理，但它们本质上都是基础设施层的外部依赖。随着系统引入更多基础设施（向量数据库、图数据库、全文搜索等），需要统一的组织方式和抽象模式，避免职责边界不清晰和重复封装。

## What Changes

- 将 `core/clients/` 重命名为 `core/infra/`，体现"基础设施层"的语义
- 将 `core/db/` 移入 `core/infra/database/`，与其他基础设施统一管理
- 在 `core/infra/` 下按数据特征分类：
  - `database/` - 关系数据库（原 `db/`）
  - `cache/` - 缓存层（原 `clients/redis.py`）
  - `storage/` - 对象存储（原 `clients/s3.py`）
  - `vector/` - 向量数据库（新增）
  - `graph/` - 图数据库（新增）
  - `search/` - 全文搜索（新增）
- 为新增的基础设施类型提供抽象基类和基础设计文档（具体实现在后续工作中完成）
- 更新所有导入路径：`from core.db.*` → `from core.infra.database.*`，`from core.clients.*` → `from core.infra.*`
- 更新架构文档和开发规范

## Capabilities

### New Capabilities
- `infra-cache`: 缓存层抽象和 Redis 实现，支持 KV 存储、分布式锁、限流计数
- `infra-storage`: 对象存储抽象和 S3/MinIO 实现，支持文件上传下载
- `infra-vector`: 向量数据库抽象和基础设计，为 Milvus/Pinecone 等提供统一接口
- `infra-graph`: 图数据库抽象和基础设计，为 NebulaGraph/Neo4j 等提供统一接口
- `infra-search`: 全文搜索抽象和基础设计，为 Elasticsearch 提供统一接口

### Modified Capabilities
- `infra-database`: 原 `core/db` 的功能，移动到 `core/infra/database/`，保持现有 API 不变

## Impact

- **代码移动**：`core/db/*` → `core/infra/database/*`，`core/clients/*` → `core/infra/cache/` 和 `core/infra/storage/`
- **导入路径变更**：所有引用 `core.db` 和 `core.clients` 的代码需要更新导入路径
- **配置变更**：`settings.py` 需要新增向量数据库、图数据库、搜索引擎的配置字段
- **文档更新**：`docs/architecture.md`、`.cursor/rules/backend.mdc`、`CLAUDE.md` 需要同步更新目录结构
- **中间件影响**：`core/middleware/session.py` 引用了 `core.db`，需要更新导入
- **脚本影响**：`scripts/check_imports.py` 可能需要更新模块路径检查规则
