## Why

BoAgent 作为 Agent 平台，需要向量数据库来支持核心功能：Agent 长期记忆检索、RAG 知识库、技能/工具语义匹配。当前缺少向量存储能力，无法实现语义搜索和记忆召回功能。

## What Changes

- 新增 `core.infra.vector` 模块，提供向量数据库客户端
- 实现 **MilvusClient**：生产环境向量存储（分布式、高性能）
- 实现 **ChromaClient**：本地向量存储（开发测试、小规模部署）
- 实现向量 CRUD 操作：插入、搜索、删除、更新
- 实现集合管理：创建、删除、列出、统计
- 支持多集合检索（Milvus 还支持 Partition 分区）
- 实现统一过滤语法（MongoDB 风格）并转换为各向量库表达式
- 同时支持同步和异步接口（`a` 前缀约定）
- 提供生命周期管理（startup/shutdown）
- 配置驱动切换向量库类型（`vector_store_type: milvus | chroma`）
- 集成到 main.py 应用启动流程

## Capabilities

### New Capabilities

- `milvus-client`: Milvus 客户端封装，提供生产级向量存储和检索能力
- `chroma-client`: ChromaDB 客户端封装，提供本地向量存储能力
- `filter-converter`: 统一过滤语法转换器，支持 Milvus 和 ChromaDB 表达式转换
- `vector-factory`: 工厂函数，根据配置返回对应的向量客户端实例

### Modified Capabilities

<!-- 无现有能力需要修改 -->

## Impact

**新增代码**：
- `backend/boagent/core/infra/vector/base.py` - 抽象基类 BaseVectorStore
- `backend/boagent/core/infra/vector/milvus.py` - MilvusClient 实现
- `backend/boagent/core/infra/vector/chroma.py` - ChromaClient 实现
- `backend/boagent/core/infra/vector/filter.py` - 过滤条件转换器（支持多后端）
- `backend/boagent/core/infra/vector/__init__.py` - 模块导出和工厂函数
- `backend/boagent/core/infra/vector/vector.md` - 使用文档

**修改代码**：
- `backend/boagent/main.py` - 添加 vector 生命周期管理
- `backend/boagent/core/config/settings.py` - 添加向量库配置项（Milvus + ChromaDB）
- `backend/boagent/core/infra/infra.md` - 更新基础设施文档

**新增依赖**：
- `pymilvus` - Milvus Python SDK（生产环境）
- `chromadb` - ChromaDB（本地开发、测试）

**测试**：
- `tests/core/infra/vector/test_base.py` - BaseVectorStore 接口测试
- `tests/core/infra/vector/test_milvus_client.py` - MilvusClient 单元测试（Mock）
- `tests/core/infra/vector/test_chroma_client.py` - ChromaClient 单元测试
- `tests/core/infra/vector/test_filter_converter.py` - FilterConverter 单元测试（支持多后端）
- `tests/core/infra/vector/test_integration.py` - 集成测试（真实 Milvus + ChromaDB）
- `tests/core/infra/vector/test_factory.py` - 工厂函数测试

**基础设施**：
- **Milvus**（生产环境）：开发环境 Docker，生产环境独立部署
- **ChromaDB**（本地开发）：纯 Python，自动持久化到本地文件，无需额外服务
