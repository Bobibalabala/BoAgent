## 1. 创建新目录结构

- [x] 1.1 创建 `backend/boagent/core/infra/` 目录
- [x] 1.2 创建 `core/infra/database/` 子目录
- [x] 1.3 创建 `core/infra/cache/` 子目录
- [x] 1.4 创建 `core/infra/storage/` 子目录
- [x] 1.5 创建 `core/infra/vector/` 子目录
- [x] 1.6 创建 `core/infra/graph/` 子目录
- [x] 1.7 创建 `core/infra/search/` 子目录
- [x] 1.8 在每个子目录创建 `__init__.py`

## 2. 迁移 database 模块（原 db/）

- [x] 2.1 复制 `core/db/db.md` 到 `core/infra/database/database.md` 并更新路径引用
- [x] 2.2 复制 `core/db/manager.py` 到 `core/infra/database/manager.py`
- [x] 2.3 复制 `core/db/session.py` 到 `core/infra/database/session.py`
- [x] 2.4 复制 `core/db/unit_of_work.py` 到 `core/infra/database/unit_of_work.py`
- [x] 2.5 复制 `core/db/base.py` 到 `core/infra/database/base.py`（如果存在）
- [x] 2.6 在 `core/infra/database/__init__.py` 导出所有公共接口
- [x] 2.7 验证 database 模块内部导入路径正确

## 3. 迁移 cache 模块（原 clients/redis.py）

- [x] 3.1 创建 `core/infra/cache/base.py`，定义 `BaseCacheStore` 抽象基类
- [x] 3.2 移动 `core/clients/redis.py` 到 `core/infra/cache/redis.py` 并实现 `RedisClient`
- [x] 3.3 创建 `core/infra/cache/memory.py`，实现 `MemoryCacheClient` 用于测试
- [x] 3.4 在 `core/infra/cache/__init__.py` 实现 `get_cache_store()` 工厂函数
- [x] 3.5 导出 `BaseCacheStore`, `RedisClient`, `MemoryCacheClient`, `get_cache_store`

## 4. 迁移 storage 模块（原 clients/s3.py）

- [x] 4.1 创建 `core/infra/storage/base.py`，定义 `BaseStorageClient` 抽象基类
- [x] 4.2 移动 `core/clients/s3.py` 到 `core/infra/storage/s3.py` 并实现 `S3Client`
- [x] 4.3 创建 `core/infra/storage/local.py`，实现 `LocalStorageClient` 用于测试
- [x] 4.4 在 `core/infra/storage/__init__.py` 实现 `get_storage_client()` 工厂函数
- [x] 4.5 导出 `BaseStorageClient`, `S3Client`, `LocalStorageClient`, `get_storage_client`

## 5. 创建 vector 模块基础设计

- [x] 5.1 创建 `core/infra/vector/base.py`，定义 `BaseVectorStore` 抽象基类
- [x] 5.2 创建 `core/infra/vector/milvus.py`，添加 `MilvusClient` 类框架（标记为 TODO）
- [x] 5.3 创建 `core/infra/vector/memory.py`，添加 `InMemoryVectorStore` 类框架（标记为 TODO）
- [x] 5.4 在 `core/infra/vector/__init__.py` 实现 `get_vector_store()` 工厂函数
- [x] 5.5 创建 `core/infra/vector/vector.md` 基础设计文档

## 6. 创建 graph 模块基础设计

- [x] 6.1 创建 `core/infra/graph/base.py`，定义 `BaseGraphStore` 抽象基类
- [x] 6.2 创建 `core/infra/graph/nebula.py`，添加 `NebulaClient` 类框架（标记为 TODO）
- [x] 6.3 在 `core/infra/graph/__init__.py` 实现 `get_graph_store()` 工厂函数
- [x] 6.4 创建 `core/infra/graph/graph.md` 基础设计文档

## 7. 创建 search 模块基础设计

- [x] 7.1 创建 `core/infra/search/base.py`，定义 `BaseSearchClient` 抽象基类
- [x] 7.2 创建 `core/infra/search/elasticsearch.py`，添加 `ElasticsearchClient` 类框架（标记为 TODO）
- [x] 7.3 在 `core/infra/search/__init__.py` 实现 `get_search_client()` 工厂函数
- [x] 7.4 创建 `core/infra/search/search.md` 基础设计文档

## 8. 创建 infra 层整体文档

- [x] 8.1 创建 `core/infra/infra.md`，整合所有子模块的设计说明
- [x] 8.2 在 `core/infra/__init__.py` 添加模块级文档字符串

## 9. 更新配置

- [x] 9.1 在 `core/config/settings.py` 添加 `cache_type` 字段（默认 "redis"）
- [x] 9.2 在 `core/config/settings.py` 添加 `storage_type` 字段（默认 "s3"）
- [x] 9.3 在 `core/config/settings.py` 添加 `vector_store_type` 字段（默认 "milvus"）
- [x] 9.4 在 `core/config/settings.py` 添加 `milvus_host` 和 `milvus_port` 字段
- [x] 9.5 在 `core/config/settings.py` 添加 `graph_store_type` 字段（默认 "nebula"）
- [x] 9.6 在 `core/config/settings.py` 添加 `nebula_host`, `nebula_port`, `nebula_user`, `nebula_password` 字段
- [x] 9.7 在 `core/config/settings.py` 添加 `search_client_type` 字段（默认 "elasticsearch"）
- [x] 9.8 在 `core/config/settings.py` 添加 `elasticsearch_url` 字段

## 10. 更新导入路径 - 中间件

- [x] 10.1 更新 `core/middleware/session.py` 中的导入：`from core.db` → `from core.infra.database`
- [x] 10.2 验证 `core/middleware/session.py` 功能正常

## 11. 更新导入路径 - 业务模块

- [x] 11.1 搜索并替换所有 `from core.db.session` → `from core.infra.database.session`
- [x] 11.2 搜索并替换所有 `from core.db.unit_of_work` → `from core.infra.database.unit_of_work`
- [x] 11.3 搜索并替换所有 `from core.db.manager` → `from core.infra.database.manager`
- [x] 11.4 搜索并替换所有 `from core.db.base` → `from core.infra.database.base`
- [x] 11.5 搜索并替换所有 `from core.db import` → `from core.infra.database import`
- [x] 11.6 搜索并替换所有 `from core.clients.redis` → `from core.infra.cache`
- [x] 11.7 搜索并替换所有 `from core.clients.s3` → `from core.infra.storage`

## 12. 验证和测试

- [x] 12.1 运行 `python3 scripts/check_imports.py` 验证导入路径正确
- [x] 12.2 运行现有测试套件，确保所有测试通过
- [x] 12.3 手动测试数据库连接功能（如果有集成测试）
- [x] 12.4 验证 `core/infra/` 下所有 `__init__.py` 导出正确

## 13. 删除旧目录

- [x] 13.1 删除 `backend/boagent/core/db/` 目录
- [x] 13.2 删除 `backend/boagent/core/clients/` 目录
- [x] 13.3 验证没有残留的 `.pyc` 或 `__pycache__` 文件引用旧路径

## 14. 更新文档

- [x] 14.1 更新 `docs/architecture.md`，将 `core/db` 和 `core/clients` 改为 `core/infra`
- [x] 14.2 更新 `docs/architecture.md` 中 infra 子模块的说明
- [x] 14.3 更新 `.cursor/rules/backend.mdc` 中的导入示例和数据库操作章节
- [x] 14.4 更新 `CLAUDE.md` 中的目录结构和导入路径
- [x] 14.5 更新 `AGENTS.md` 中的目录结构和导入路径（保持与 CLAUDE.md 一致）
- [x] 14.6 更新 `.cursor/rules/boagent.mdc` 中的目录结构（保持与 CLAUDE.md 一致）
- [x] 14.7 删除或归档 `backend/boagent/core/clients/clients.md`（内容已合并到 `infra.md`）

## 15. 更新导入检查脚本

- [x] 15.1 检查 `scripts/check_imports.py` 是否需要更新模块路径规则
- [x] 15.2 如果需要，更新脚本以识别 `core.infra` 而非 `core.db` 和 `core.clients`
- [x] 15.3 再次运行脚本验证所有检查通过
